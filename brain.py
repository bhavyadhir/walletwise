"""brain.py - the logic: quick-add parser, next-month forecast with backtest, safe-to-spend, demo data."""
import re
from datetime import date, timedelta
import numpy as np, pandas as pd
from sklearn.linear_model import LinearRegression
from spending import make_statement, clean, categorize, normalize, TH

def parse_quick(text):
    """
    Parse natural language expense list.
    Supports: 'chai 20, zomato 450 yesterday, auto rickshaw 80, petrol rs 500'
    Strategy: last number in each segment is the amount; optional trailing 'today'/'yesterday'.
    """
    out = []
    # Split on commas, semicolons, or newlines
    for part in re.split(r"[,\n;]+", text):
        part = part.strip()
        if not part:
            continue
        # Detect trailing day keyword
        when_match = re.search(r"\b(today|yesterday)\s*$", part, re.I)
        day_offset = 0
        if when_match:
            if when_match.group(1).lower() == "yesterday":
                day_offset = 1
            part = part[:when_match.start()].strip()

        # Strip optional currency prefix before the last number
        # Find the LAST number in the string — that's the amount
        num_matches = list(re.finditer(r"(?:₹|rs\.?\s*)?(\d+(?:\.\d+)?)", part, re.I))
        if not num_matches:
            continue
        last_match = num_matches[-1]
        amt = float(last_match.group(1))
        # Everything before that last number (excluding any currency symbol right before it) is the merchant
        note_raw = part[:last_match.start()].strip()
        # Clean up trailing currency symbols / spaces
        note_raw = re.sub(r"[₹\s]+$", "", note_raw).strip()
        if not note_raw:
            continue
        day = date.today() - timedelta(days=day_offset)
        out.append((day, amt, note_raw.title()))
    return out

def guess(model, note):
    p = model.predict_proba(pd.Series([normalize(note)]))[0]
    return model.classes_[p.argmax()] if p.max() >= TH else "Other"

def safe_to_spend(income, goal, spent, bills_due, days_left):
    return (income - goal - spent - bills_due) / max(days_left, 1)

def _predict(h, kind):
    if kind == "Same as last month": return h[-1]
    if kind == "Weighted 3-month average": return float(np.average(h[-3:], weights=[1, 2, 3]))
    return max(0.0, float(LinearRegression().fit(np.arange(len(h)).reshape(-1, 1), h).predict([[len(h)]])[0]))

MODELS = ["Same as last month", "Weighted 3-month average", "Trend line"]

def forecast(df):
    """Per-category next-month plan. Backtests 3 models on the last 3 months and uses the one with the lowest error."""
    d = df.assign(m=df.day.dt.to_period("M")); d = d[d.m < pd.Period(date.today(), "M")]
    pv = d.pivot_table(index="m", columns="category", values="amount", aggfunc="sum").fillna(0).sort_index().iloc[-12:]
    if len(pv) < 5: return None, None
    err = {k: [] for k in MODELS}
    for back in (3, 2, 1):
        tr, actual = pv.iloc[:-back], pv.iloc[-back]
        for k in MODELS: err[k].append(np.array([abs(_predict(tr[c].values, k) - actual[c]) for c in pv.columns]))
    mae = {k: float(np.mean(err[k])) for k in MODELS}; best = min(mae, key=mae.get)
    cat_err = np.mean(err[best], axis=0); rows = []
    for i, c in enumerate(pv.columns):
        f = _predict(pv[c].values, best); a3 = pv[c].values[-3:].mean()
        rows.append({"category": c, "forecast": f, "low": max(0, f - cat_err[i]), "high": f + cat_err[i],
                     "why": f"{best} | last 3 months avg {a3:,.0f} | forecast is {((f - a3) / a3 * 100 if a3 else 0):+.0f}% vs that average"})
    return pd.DataFrame(rows).sort_values("forecast", ascending=False), {"mae": mae, "best": best, "months": len(pv)}

def demo_data(model):
    """12 months of synthetic transactions (from the project's generator), shifted so the newest is today."""
    raw, _ = make_statement(); d, _ = clean(raw); d = categorize(d, model)
    d["Date"] = d.Date + (pd.Timestamp(date.today()) - d.Date.max())
    d["category"] = d.category.replace("Needs review", "Other")
    return [(r.Date.date().isoformat(), float(r.Amount), r.category, r.merchant.title(), "UPI") for r in d.itertuples()]
