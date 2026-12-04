"""Personal Spending Analyzer: messy bank/UPI statement -> clean -> SQL -> ML categories -> unusual spends."""
import json, re, sqlite3
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

MERCHANTS = {
    "Food": ["Zomato", "Swiggy", "Dominos Pizza", "Cafe Coffee Day", "Starbucks", "Barista", "McDonalds", "Haldirams", "Burger King", "Chai Point"],
    "Groceries": ["BigBasket", "Blinkit", "Zepto", "DMart", "Reliance Fresh", "More Supermarket", "Spencers", "Natures Basket", "Local Kirana", "Amul Parlour"],
    "Transport": ["Uber", "Ola Cabs", "Rapido", "IRCTC", "Indian Oil Petrol", "HP Petrol Pump", "Delhi Metro", "RedBus", "FASTag Recharge", "BluSmart"],
    "Shopping": ["Amazon", "Flipkart", "Myntra", "Ajio", "Decathlon", "Croma", "Nykaa", "Lifestyle Stores", "Pantaloons", "Westside"],
    "Bills": ["Airtel Postpaid", "Jio Recharge", "BSES Electricity", "Tata Power", "Indane Gas", "ACT Fibernet", "Vodafone Idea", "BESCOM", "Mahanagar Gas", "Water Board"],
    "Entertainment": ["Netflix", "Spotify", "BookMyShow", "PVR Cinemas", "Hotstar", "Steam Games", "YouTube Premium", "INOX", "Amazon Prime", "Zee5"],
    "Health": ["Apollo Pharmacy", "1mg", "PharmEasy", "Cult Fit", "Practo", "Medplus", "Dr Lal PathLabs", "Netmeds", "Max Hospital", "Golds Gym"],
    "Education": ["Coursera", "Udemy", "Unacademy", "Byjus", "Skillshare", "LinkedIn Learning", "Cambridge Books", "Crossword Books", "Stationery Hub", "Kindle Store"],
}
RANGE = {"Food": (120, 700), "Groceries": (200, 2500), "Transport": (60, 1500), "Shopping": (400, 5000),
         "Bills": (199, 2500), "Entertainment": (149, 1200), "Health": (150, 2500), "Education": (300, 4000)}
TEMPLATES = ["UPI/{m}/{i}/Payment", "{m} ORDER {i}", "POS {m} {c}", "{m}*{i}", "PAYTM-{m}", "UPI-{m}-{i}@okaxis"]
CITIES = ["NEW DELHI", "PUNE", "BENGALURU", "MUMBAI", "GURGAON"]
KEYWORDS = {"zomato": "Food", "swiggy": "Food", "bigbasket": "Groceries", "blinkit": "Groceries", "dmart": "Groceries",
            "uber": "Transport", "ola": "Transport", "irctc": "Transport", "petrol": "Transport", "amazon": "Shopping",
            "flipkart": "Shopping", "myntra": "Shopping", "recharge": "Bills", "electricity": "Bills", "airtel": "Bills",
            "netflix": "Entertainment", "spotify": "Entertainment", "bookmyshow": "Entertainment", "pharmacy": "Health",
            "apollo": "Health", "coursera": "Education", "udemy": "Education"}


def synth_rows(rng, merchants, n):
    """Fake statement lines with realistic mess: random templates, casing, typos."""
    rows = []
    for _ in range(n):
        cat = rng.choice(list(merchants))
        name = str(rng.choice(merchants[cat]))
        if rng.random() < 0.08:
            k = int(rng.integers(1, len(name)))
            name = name[:k] + name[k + 1:]
        name = name.upper() if rng.random() < 0.6 else name
        desc = str(rng.choice(TEMPLATES)).format(m=name, i=rng.integers(10**5, 10**9), c=rng.choice(CITIES))
        rows.append((desc, round(float(rng.uniform(*RANGE[cat])), 2), cat))
    return pd.DataFrame(rows, columns=["Description", "Amount", "Category"])


def make_statement(seed=7, n=650):
    """A 12-month statement with the problems real exports have: bad dates, commas, blanks, duplicates, spikes."""
    rng = np.random.default_rng(seed)
    df = synth_rows(rng, MERCHANTS, n)
    days = pd.Timestamp("2025-10-01") + pd.to_timedelta(rng.integers(0, 365, n), unit="D")
    df["Date"] = [d.strftime("%d/%m/%Y") if rng.random() < 0.5 else d.strftime("%d-%b-%y") for d in days]
    for i, (c, amt) in enumerate([("Shopping", 31500), ("Health", 24800), ("Education", 18900), ("Food", 6400), ("Transport", 14200), ("Entertainment", 7900)]):
        df.loc[i * 90 + 40, ["Amount", "Category"]] = [amt, c]
    labels = df.pop("Category")
    df["Amount"] = df.Amount.map(lambda a: f"{a:,.2f}")
    df.loc[rng.choice(n, 8, replace=False), "Amount"] = None
    df.loc[rng.choice(n, 6, replace=False), "Date"] = "not a date"
    df = pd.concat([df, df.sample(15, random_state=1)], ignore_index=True)
    return df[["Date", "Description", "Amount"]], labels


def normalize(desc):
    """Strip the noise (UPI, order ids, @bank, symbols) so only the merchant name is left."""
    s = re.sub(r"\b(upi|pos|paytm|payment|order)\b|@\w+|\d+|[^a-z ]", " ", str(desc).lower())
    return re.sub(r"\s+", " ", s).strip()


def clean(raw):
    """Returns (clean dataframe, report of what was fixed or dropped)."""
    df = raw.copy()
    report = {"rows_in": len(df), "duplicates": int(df.duplicated().sum())}
    df = df.drop_duplicates()
    df["Amount"] = pd.to_numeric(df.Amount.astype(str).str.replace(",", ""), errors="coerce")
    df["Date"] = pd.to_datetime(df.Date, format="mixed", dayfirst=True, errors="coerce")
    report["bad_amount"], report["bad_date"] = int(df.Amount.isna().sum()), int(df.Date.isna().sum())
    df = df.dropna(subset=["Amount", "Date"])
    df["merchant"] = df.Description.map(normalize)
    report["rows_out"] = len(df)
    return df.reset_index(drop=True), report


def fit_model(merchants, n, seed):
    d = synth_rows(np.random.default_rng(seed), merchants, n)
    model = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)), LogisticRegression(max_iter=2000))
    return model.fit(d.Description.map(normalize), d.Category)


TH = 0.45  # below this confidence a line is sent to "Needs review" instead of guessing


def evaluate():
    """Two honest tests, each against a keyword-rule baseline: (1) merchants seen before but messy text,
    (2) merchants the model has never seen, where it should hold back instead of guessing."""
    def rules(norm):
        return norm.map(lambda s: next((c for k, c in KEYWORDS.items() if k in s), "Shopping"))
    model = fit_model(MERCHANTS, 2500, 1)
    t = synth_rows(np.random.default_rng(2), MERCHANTS, 800)
    n = t.Description.map(normalize)
    seen = {c: m[:7] for c, m in MERCHANTS.items()}
    unseen = {c: m[7:] for c, m in MERCHANTS.items()}
    m2 = fit_model(seen, 2500, 1)
    u = synth_rows(np.random.default_rng(3), unseen, 800)
    nu = u.Description.map(normalize)
    p = m2.predict_proba(nu)
    sure = p.max(axis=1) >= TH
    pred = m2.classes_[p.argmax(axis=1)]
    return {"test_rows": len(t),
            "known": {"ml": round(float((model.predict(n) == t.Category).mean()), 3), "keywords": round(float((rules(n) == t.Category).mean()), 3)},
            "unseen": {"flagged_for_review": round(float(1 - sure.mean()), 3),
                       "accuracy_when_confident": round(float((pred[sure] == u.Category[sure]).mean()), 3) if sure.any() else None,
                       "keywords": round(float((rules(nu) == u.Category).mean()), 3)}}


def categorize(df, model):
    df = df.copy()
    p = model.predict_proba(df.merchant)
    df["category"] = np.where(p.max(axis=1) >= TH, model.classes_[p.argmax(axis=1)], "Needs review")
    return df


def to_sql(df):
    con = sqlite3.connect(":memory:")
    df.assign(date=df.Date.dt.strftime("%Y-%m-%d")).rename(columns={"Amount": "amount"})[["date", "merchant", "amount", "category"]].to_sql("txn", con, index=False)
    return con


def monthly(con):
    return pd.read_sql("SELECT strftime('%Y-%m', date) AS month, category, ROUND(SUM(amount)) AS total FROM txn GROUP BY month, category ORDER BY month", con)


def top_merchants(con, n=8):
    return pd.read_sql(f"SELECT merchant, ROUND(SUM(amount)) AS total, COUNT(*) AS visits FROM txn GROUP BY merchant ORDER BY total DESC LIMIT {n}", con)


def unusual(df):
    """Flag a spend if it is far above what is normal for its category (3 x IQR above the upper quartile)."""
    q1, q3 = df.groupby("category").Amount.transform(lambda s: s.quantile(.25)), df.groupby("category").Amount.transform(lambda s: s.quantile(.75))
    return df[df.Amount > q3 + 3 * (q3 - q1)].sort_values("Amount", ascending=False)


if __name__ == "__main__":
    raw, truth = make_statement()
    raw.to_csv("data/sample_statement.csv", index=False)
    df, report = clean(raw)
    df = categorize(df, fit_model(MERCHANTS, 3000, 3))
    con = to_sql(df)
    metrics = {"model": evaluate(), "cleaning": report}
    json.dump(metrics, open("metrics.json", "w"), indent=2)
    print(json.dumps(metrics, indent=1)); print(len(unusual(df)), "unusual;", df.Amount.sum().round())
    out = {"total": float(df.Amount.sum()), "monthly": monthly(con).to_dict("records"), "metrics": metrics,
           "unusual": [[r.Date.strftime("%d %b %Y"), r.merchant.title(), r.category, float(r.Amount)] for r in unusual(df).head(8).itertuples()]}
    html = open("docs/template.html").read() if __import__("os").path.exists("docs/template.html") else "__DATA__"
    open("docs/index.html", "w").write(html.replace("__DATA__", json.dumps(out, separators=(",", ":"))))
