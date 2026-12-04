import json
import pandas as pd
import plotly.express as px
import streamlit as st
from spending import MERCHANTS, fit_model, clean, categorize, to_sql, monthly, top_merchants, unusual

COLORS = {"Food": "#E4572E", "Groceries": "#76B041", "Transport": "#2E86AB", "Shopping": "#A23B72", "Bills": "#5C677D",
          "Entertainment": "#F2A900", "Health": "#17BEBB", "Education": "#7B6FD6", "Needs review": "#B4BCC8"}
st.set_page_config(page_title="Spend Ledger", page_icon="₹", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Familjen+Grotesk:wght@500;700&family=Public+Sans:wght@400;500&display=swap');
html,body,[class*="css"]{font-family:'Public Sans',sans-serif;color:#0F1B2D}.stApp{background:#F3F5F7}
h1,h2,h3{font-family:'Familjen Grotesk',sans-serif!important;letter-spacing:-.02em}h1{font-size:2.6rem!important}
.big{font:700 4.2rem 'Familjen Grotesk';letter-spacing:-.03em;line-height:1}.lab{color:#5d6b7e;margin-bottom:14px}
.strip{display:flex;height:34px;border-radius:6px;overflow:hidden;margin:18px 0 8px}.key{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:.9rem;margin-bottom:24px}
.key i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def model():
    return fit_model(MERCHANTS, 3000, 3)


st.title("Spend Ledger")
src = st.sidebar.file_uploader("Your statement (CSV)", type="csv", help="Needs columns: Date, Description, Amount")
st.sidebar.caption("Using the built-in sample statement." if not src else "Your file stays on your computer.")
raw = pd.read_csv(src) if src else pd.read_csv("data/sample_statement.csv")
if not {"Date", "Description", "Amount"} <= set(raw.columns):
    st.error("The CSV needs three columns named Date, Description and Amount.")
    st.stop()

df, report = clean(raw)
df = categorize(df, model())
fixes = st.session_state.setdefault("fixes", {})
df["category"] = df.merchant.map(fixes).fillna(df.category)
con = to_sql(df)
by_cat = df.groupby("category").Amount.sum().sort_values(ascending=False)
months = df.Date.dt.to_period("M").nunique()

st.markdown(f"<div class='big'>₹{df.Amount.sum():,.0f}</div><div class='lab'>spent over {months} months, about ₹{df.Amount.sum()/months:,.0f} a month</div>"
            "<div class='strip'>" + "".join(f"<div style='width:{v/by_cat.sum()*100:.2f}%;background:{COLORS[c]}'></div>" for c, v in by_cat.items()) + "</div>"
            "<div class='key'>" + "".join(f"<span><i style='background:{COLORS[c]}'></i>{c} {v/by_cat.sum():.0%}</span>" for c, v in by_cat.items()) + "</div>", unsafe_allow_html=True)

st.subheader("Month by month")
fig = px.bar(monthly(con), x="month", y="total", color="category", color_discrete_map=COLORS, labels={"total": "₹", "month": ""})
fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", legend_title=None, margin=dict(t=10), height=360)
st.plotly_chart(fig)

c1, c2 = st.columns(2)
c1.subheader("Where it goes most")
c1.dataframe(top_merchants(con).assign(merchant=lambda d: d.merchant.str.title()), hide_index=True)
c2.subheader("Unusual spends")
c2.caption("Far above what is normal for that category.")
u = unusual(df)
c2.dataframe(u.assign(Date=u.Date.dt.strftime("%d %b %Y"), merchant=u.merchant.str.title())[["Date", "merchant", "category", "Amount"]], hide_index=True)

todo = sorted(df.loc[df.category == "Needs review", "merchant"].unique())
with st.expander(f"Needs your review ({len(todo)} merchants)", expanded=bool(todo)):
    st.caption("The model holds back when it hasn't seen a merchant. Pick a category once and every line from that merchant updates.")
    if todo:
        ed = st.data_editor(pd.DataFrame({"merchant": todo, "category": "Needs review"}), hide_index=True, disabled=["merchant"],
                            column_config={"category": st.column_config.SelectboxColumn(options=list(MERCHANTS) + ["Needs review"])})
        fixes.update({m: c for m, c in zip(ed.merchant, ed.category) if c != "Needs review"})
    else:
        st.write("Nothing to review.")
with st.expander("How the file was cleaned"):
    st.write(f"{report['rows_in']} rows in, {report['rows_out']} kept. Removed {report['duplicates']} exact duplicates, "
             f"{report['bad_amount']} rows with no usable amount, {report['bad_date']} rows with no usable date.")
with st.expander("How accurate is the categorizer?"):
    m = json.load(open("metrics.json"))["model"]
    st.write(f"**Merchants it has seen:** {m['known']['ml']:.0%} right vs {m['known']['keywords']:.0%} for simple keyword rules. "
             "This is synthetic data with a fixed merchant list, so treat it as the best case.")
    st.write(f"**Merchants it has never seen:** it sends {m['unseen']['flagged_for_review']:.0%} to review. "
             f"Of the rest, only {m['unseen']['accuracy_when_confident']:.0%} were right, so the review step matters.")
