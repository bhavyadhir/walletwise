"""WalletWise — smart personal finance tracker with AI insights and chatbot."""
import calendar, html, time, random
from datetime import date, timedelta
import pandas as pd, plotly.express as px, plotly.graph_objects as go, streamlit as st
import brain, db
from spending import MERCHANTS, fit_model

COL = {
    "Food": "#E4572E", "Groceries": "#76B041", "Transport": "#2E86AB",
    "Shopping": "#A23B72", "Bills": "#5C677D", "Entertainment": "#F2A900",
    "Health": "#17BEBB", "Education": "#7B6FD6", "Other": "#B4BCC8"
}

PRESETS = {
    "🎓 Student":           {"Food":3000,"Groceries":1500,"Transport":1500,"Shopping":1000,"Bills":500,"Entertainment":500,"Health":500,"Education":3000},
    "💼 Young Professional":{"Food":5000,"Groceries":3000,"Transport":3000,"Shopping":4000,"Bills":2000,"Entertainment":2000,"Health":1000,"Education":1000},
    "👨‍👩‍👧 Family":         {"Food":8000,"Groceries":6000,"Transport":4000,"Shopping":5000,"Bills":5000,"Entertainment":2000,"Health":3000,"Education":4000},
    "🧓 Senior":            {"Food":4000,"Groceries":4000,"Transport":2000,"Shopping":2000,"Bills":3000,"Entertainment":1000,"Health":5000,"Education":500},
}

st.set_page_config(page_title="WalletWise", page_icon="💰", layout="wide")
db.init()

# ─────────────────────────────────────────── CSS ────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800;900&display=swap');
html,body,[class*="css"],.stApp{font-family:'Plus Jakarta Sans',system-ui,sans-serif}
#MainMenu,footer,header[data-testid="stHeader"]{visibility:hidden;height:0}
.block-container{padding-top:1.6rem;max-width:1300px}

/* ── Sidebar ── */
[data-testid=stSidebar]{background:linear-gradient(180deg,#06091A 0%,#0D1530 60%,#06091A 100%);border-right:1px solid rgba(99,102,241,.18)}
[data-testid=stSidebar] *{color:#C8D0E7!important}
[data-testid=stSidebar] [role=radiogroup]{gap:5px}
[data-testid=stSidebar] [role=radiogroup] label{padding:11px 16px;border-radius:14px;transition:.2s;border:1px solid transparent}
[data-testid=stSidebar] [role=radiogroup] label:hover{background:rgba(99,102,241,.14);border-color:rgba(99,102,241,.25)}
[data-testid=stSidebar] [role=radiogroup] label:has(input:checked){background:linear-gradient(135deg,rgba(99,102,241,.28),rgba(168,85,247,.18));border-color:rgba(99,102,241,.5);box-shadow:0 0 18px rgba(99,102,241,.22)}
[data-testid=stSidebar] [data-testid=stRadioOption]>div>div:first-child{display:none}
[data-testid=stSidebar] .stButton>button{background:rgba(99,102,241,.14)!important;border:1px solid rgba(99,102,241,.35)!important;border-radius:12px!important}
[data-testid=stSidebar] .stButton>button:hover{background:rgba(99,102,241,.28)!important;box-shadow:0 0 14px rgba(99,102,241,.3)}
.brand{font-size:1.55rem;font-weight:900;letter-spacing:-1px;margin:.4rem 0 1.4rem}
.brand span{background:linear-gradient(135deg,#818CF8,#A78BFA);-webkit-background-clip:text;-webkit-text-fill-color:transparent}

/* ── Cards ── */
.kcard{background:#fff;border-radius:20px;padding:20px 22px;box-shadow:0 4px 22px rgba(15,27,45,.07);border:1px solid rgba(99,102,241,.1);height:100%}
.kcard .kl{color:#6B778C;font-size:.76rem;font-weight:700;text-transform:uppercase;letter-spacing:.8px}
.kcard .kv{font-size:1.75rem;font-weight:900;margin:.2rem 0;color:#0A0F1E;line-height:1.1}
.kcard .ks{font-size:.83rem;margin-top:3px}

/* ── Hero ── */
.hero{background:linear-gradient(135deg,#4F46E5 0%,#7C3AED 45%,#EC4899 100%);border-radius:22px;padding:26px 30px;color:#fff;box-shadow:0 18px 55px -12px rgba(79,70,229,.6);position:relative;overflow:hidden}
.hero::before{content:'';position:absolute;top:-60%;right:-15%;width:320px;height:320px;border-radius:50%;background:rgba(255,255,255,.05)}
.hero .hl{opacity:.8;font-weight:700;font-size:.82rem;letter-spacing:1.8px;text-transform:uppercase}
.hero .hv{font-size:3.6rem;font-weight:900;letter-spacing:-3px;line-height:1;margin:.25rem 0}
.hero .hs{opacity:.85;font-size:.87rem;line-height:1.6}

/* ── Onboarding ── */
.ob-card{background:linear-gradient(135deg,#F0F4FF,#F5F0FF);border:2px dashed #818CF8;border-radius:22px;padding:30px;text-align:center}
.ob-step{background:#fff;border-radius:14px;padding:14px 18px;margin:8px 0;border:1px solid #E8ECF3;display:flex;align-items:center;gap:12px;font-weight:600;color:#374151}

/* ── Insight cards ── */
.ic{border-radius:15px;padding:13px 17px;margin-bottom:9px;font-size:.9rem;line-height:1.5}
.ic-good{background:linear-gradient(135deg,#F0FDF4,#DCFCE7);border:1px solid #86EFAC}
.ic-warn{background:linear-gradient(135deg,#FFFBEB,#FEF3C7);border:1px solid #FCD34D}
.ic-info{background:linear-gradient(135deg,#EFF6FF,#DBEAFE);border:1px solid #93C5FD}
.ic-ai{background:linear-gradient(135deg,#F5F3FF,#EDE9FE);border:1px solid #C4B5FD}

/* ── Streak ── */
.sc{background:linear-gradient(135deg,#FFF7ED,#FEF3C7);border:1px solid #FDBA74;border-radius:16px;padding:15px 18px;text-align:center}

/* ── Chat ── */
.chat-msg-user{background:linear-gradient(135deg,#4F46E5,#7C3AED);color:#fff;border-radius:18px 18px 4px 18px;padding:10px 16px;margin:6px 0 6px 60px;font-size:.9rem;line-height:1.5}
.chat-msg-bot{background:#F8FAFF;border:1px solid #E0E7FF;color:#1E293B;border-radius:18px 18px 18px 4px;padding:10px 16px;margin:6px 60px 6px 0;font-size:.9rem;line-height:1.5}
.chat-wrap{max-height:400px;overflow-y:auto;padding:4px 2px}

/* ── Misc ── */
.chip{display:inline-block;padding:4px 11px;border-radius:99px;font-size:.72rem;font-weight:700}
.bad{background:#FDE8E8;color:#C0392B}.warn{background:#FFF3D6;color:#B7791F}.ok{background:#DDF6E8;color:#1A9E5F}.grey{background:#EDF0F5;color:#5C677D}
.banner{background:linear-gradient(135deg,#FFFBEB,#FFF7ED);border:1px solid #FCD34D;border-radius:15px;padding:13px 17px;margin-bottom:15px;color:#92400E;font-weight:500}
.sh{font-size:1.08rem;font-weight:800;margin:1.5rem 0 .6rem;color:#0A0F1E}
.badge{background:#EEF2FF;color:#4F46E5;border-radius:99px;padding:3px 10px;font-size:.71rem;font-weight:700}
.up{color:#DC2626;font-weight:600;font-size:.84rem}.down{color:#059669;font-weight:600;font-size:.84rem}.mut{color:#6B778C;font-size:.84rem}
.stButton>button{border-radius:12px;font-weight:700;transition:all .2s}
.stButton>button:hover{transform:translateY(-1px);box-shadow:0 4px 14px rgba(0,0,0,.13)}
div[data-testid=stVerticalBlockBorderWrapper]{border-radius:18px}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────── helpers ────────────────────────

@st.cache_resource
def model():
    return fit_model(MERCHANTS, 3000, 3)

def inr(x):
    return ("-" if x < 0 else "") + f"₹{abs(x):,.0f}"

def esc(s):
    return html.escape(str(s))

def kcard(label, value, sub="", icon=""):
    return (f'<div class="kcard"><div class="kl">{icon} {label}</div>'
            f'<div class="kv">{value}</div>'
            f'<div class="ks">{sub}</div></div>')

def style_fig(fig, h=330):
    fig.update_layout(height=h, margin=dict(l=0,r=0,t=10,b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Plus Jakarta Sans,Segoe UI,sans-serif", color="#0A0F1E"),
        legend_title_text="")
    fig.update_xaxes(showgrid=False, title=None)
    fig.update_yaxes(gridcolor="#E8ECF3", title=None)
    return fig

def compute_streak(df):
    if df.empty: return 0
    days = set(df["day"].dt.date.tolist())
    streak, check = 0, date.today()
    while check in days:
        streak += 1; check -= timedelta(days=1)
    return streak

def due_info(b):
    d = (pd.Timestamp(b["due"]).date() - date.today()).days
    if d < 0:   return d, "bad",  f"Overdue by {-d} day{'s' if d<-1 else ''}"
    if d <= b["remind"]: return d, "warn", "Due today" if d==0 else f"Due in {d} day{'s' if d>1 else ''}"
    return d, "grey", f"Due in {d} days"

# ─────────────────────────────────────────── AI insights engine ─────────────

def ai_insights(df, u, bl):
    """Generate rich, data-driven textual insights. No external API needed."""
    tips = []
    if df.empty:
        return [("info","💡","Start tracking to unlock AI insights — every rupee logged teaches the engine more about your habits.")]

    t = date.today()
    ym = t.strftime("%Y-%m")
    prev_ym = (t.replace(day=1) - timedelta(1)).strftime("%Y-%m")
    cur  = df[df["day"].dt.strftime("%Y-%m") == ym]
    prev = df[df["day"].dt.strftime("%Y-%m") == prev_ym]

    # 1. Weekend vs weekday food
    food = df[df["category"]=="Food"].copy()
    if len(food) >= 8:
        food["dow"] = food["day"].dt.dayofweek
        wknd = food[food["dow"]>=5]["amount"].mean() or 0
        wkdy = food[food["dow"]<5]["amount"].mean() or 1
        pct = (wknd-wkdy)/wkdy*100
        if pct > 20:
            tips.append(("warn","🍕",f"You spend {pct:.0f}% more on food on weekends (avg {inr(wknd)}) vs weekdays (avg {inr(wkdy)}). Meal prepping on Sundays could save you up to {inr((wknd-wkdy)*8)} a month."))
        else:
            tips.append(("good","🥗",f"Your weekend food spending is well-controlled — only {abs(pct):.0f}% {'more' if pct>0 else 'less'} than weekdays. Keep it up!"))

    # 2. Biggest single expense this month
    if not cur.empty:
        row = cur.loc[cur["amount"].idxmax()]
        tips.append(("info","💸",f"Your biggest expense this month was {inr(row['amount'])} at {esc(str(row['note']))} ({row['category']})."))

    # 3. Month-over-month total
    if not prev.empty and not cur.empty:
        cur_tot = cur["amount"].sum()
        prev_tot = prev[prev["day"].dt.day <= t.day]["amount"].sum()
        if prev_tot > 0:
            delta = (cur_tot - prev_tot)/prev_tot*100
            emoji = "📉" if delta < 0 else "📈"
            mood = "down" if delta < 0 else "up"
            tips.append((mood, emoji, f"You've spent {inr(cur_tot)} so far this month, {abs(delta):.0f}% {'less' if delta<0 else 'more'} than the same period last month ({inr(prev_tot)})."))

    # 4. Category spike detection
    if len(df) >= 30:
        cat_avg = df.groupby("category")["amount"].mean()
        for _, row in cur.iterrows():
            if row["category"] in cat_avg and row["amount"] > cat_avg[row["category"]] * 3:
                tips.append(("warn","⚠️",f"Unusual spike: {inr(row['amount'])} at {esc(str(row['note']))} — your average {row['category']} transaction is only {inr(cat_avg[row['category']])}."))
                break

    # 5. Saving pace
    budget = u["income"] - u["goal"]
    days_gone = t.day
    days_in_month = calendar.monthrange(t.year, t.month)[1]
    cur_spent = cur["amount"].sum() if not cur.empty else 0
    pace = cur_spent / days_gone * days_in_month if days_gone else 0
    if pace > budget * 1.15:
        tips.append(("warn","🚨",f"At your current pace you'll spend {inr(pace)} this month — {inr(pace-budget)} over your budget of {inr(budget)}. Slow down on {cur.groupby('category')['amount'].sum().idxmax() if not cur.empty else 'discretionary'} spending."))
    elif pace < budget * 0.75:
        tips.append(("good","🎉",f"Great discipline! At this pace you'll spend only {inr(pace)} this month — {inr(budget-pace)} under budget. Consider topping up your savings goal."))

    # 6. Top merchant insight
    if len(df) >= 10:
        top_m = df.groupby("note")["amount"].sum().idxmax()
        top_amt = df.groupby("note")["amount"].sum().max()
        tips.append(("info","🏪",f"All-time you've spent the most at {esc(str(top_m))} — a total of {inr(top_amt)}."))

    # 7. Bill reminder insight
    urgent_bills = [b for b in bl if due_info(b)[1] in ("bad","warn")]
    if urgent_bills:
        total_urgent = sum(b["amount"] for b in urgent_bills)
        tips.append(("warn","🔔",f"{len(urgent_bills)} bill{'s' if len(urgent_bills)>1 else ''} need attention totalling {inr(total_urgent)}. Pay on time to avoid late fees."))

    # 8. Streak motivation
    streak = compute_streak(df)
    if streak >= 7:
        tips.append(("good","🔥",f"Incredible! You've logged expenses {streak} days in a row. Consistent tracking is the #1 habit of financially healthy people."))
    elif streak == 0 and not df.empty:
        tips.append(("warn","💤",f"You haven't logged anything today. Even one entry keeps your streak alive and your budget accurate!"))

    random.shuffle(tips)
    return tips[:5]

# ─────────────────────────────────────────── chatbot ────────────────────────

def chatbot_reply(msg, df, u, bl):
    """Rule-based finance chatbot — no API key, instant responses."""
    msg_l = msg.lower().strip()
    t = date.today()
    ym = t.strftime("%Y-%m")
    cur = df[df["day"].dt.strftime("%Y-%m") == ym] if not df.empty else pd.DataFrame()
    spent = cur["amount"].sum() if not cur.empty else 0.0
    budget = u["income"] - u["goal"]
    days_left = calendar.monthrange(t.year, t.month)[1] - t.day + 1
    due_left = sum(b["amount"] for b in bl if b["due"][:7] == ym and b["due"] >= str(t))
    safe = brain.safe_to_spend(u["income"], u["goal"], spent, due_left, days_left)

    # Greetings
    if any(w in msg_l for w in ["hi","hello","hey","hii","namaste"]):
        return f"Hey {u['name'].split()[0]}! 👋 I'm your WalletWise assistant. Ask me anything about your spending, budget, or savings!"

    # Safe to spend
    if any(w in msg_l for w in ["safe","spend today","can i spend","afford"]):
        return f"Your safe-to-spend today is **{inr(max(safe,0))}**. That's based on: {inr(u['income'])} income − {inr(u['goal'])} savings goal − {inr(spent)} spent − {inr(due_left)} bills remaining, divided by {days_left} days left."

    # Spending this month
    if any(w in msg_l for w in ["spent","spending","this month","how much"]):
        top_cat = cur.groupby("category")["amount"].sum().idxmax() if not cur.empty else "—"
        return f"You've spent **{inr(spent)}** this month so far. Your biggest category is **{top_cat}**. Budget remaining: {inr(budget - spent - due_left)}."

    # Bills
    if any(w in msg_l for w in ["bill","bills","due","pay","reminder"]):
        urgent = [b for b in bl if due_info(b)[1] in ("bad","warn")]
        if not bl:
            return "You have no bills set up yet. Go to the Bills page to add recurring ones like rent, electricity, or EMIs."
        if urgent:
            names = ", ".join(f"{b['name']} ({inr(b['amount'])})" for b in urgent)
            return f"⚠️ {len(urgent)} bill{'s' if len(urgent)>1 else ''} need attention: **{names}**. Head to the Bills page to mark them paid."
        return f"You have {len(bl)} bills set up. None are urgently due right now — all good! 🎉"

    # Savings
    if any(w in msg_l for w in ["save","savings","goal","target"]):
        saved_potential = budget - spent - due_left
        return f"Your savings goal is **{inr(u['goal'])}** per month. Based on current spending, you could save **{inr(max(saved_potential,0))}** this month. {'Great pace! 🎉' if saved_potential >= u['goal'] else 'You might need to cut back to hit your goal.'}"

    # Top merchants
    if any(w in msg_l for w in ["merchant","where","most","shop","shopping","food","zomato","swiggy"]):
        if df.empty:
            return "No expenses logged yet. Add some to see where your money goes!"
        top = df.groupby("note")["amount"].sum().sort_values(ascending=False).head(3)
        lines = "\n".join(f"- **{esc(str(m))}**: {inr(v)}" for m, v in top.items())
        return f"Your top 3 merchants all-time:\n{lines}"

    # Income
    if any(w in msg_l for w in ["income","salary","earn"]):
        return f"Your monthly income is set to **{inr(u['income'])}**. You can update this in Settings."

    # Tips
    if any(w in msg_l for w in ["tip","advice","suggest","help","idea","improve"]):
        tips_pool = [
            "Track every expense, even small ones — they add up fast. Even chai ₹20 twice daily = ₹1,200/month!",
            "The 50/30/20 rule: 50% on needs, 30% on wants, 20% on savings. Your current split might surprise you.",
            "Automate your savings — transfer your goal amount on salary day before you can spend it.",
            "Review your subscriptions monthly. Unused apps and OTT plans can silently drain hundreds per month.",
            "Use the Quick Add feature to log expenses on the go — the habit of tracking is the most valuable one.",
        ]
        return f"💡 Finance tip: {random.choice(tips_pool)}"

    # Streak
    if any(w in msg_l for w in ["streak","days","logged","habit"]):
        s = compute_streak(df)
        cont = "Keep it going — you're building a great habit! 🔥" if s > 0 else "Log an expense today to start your streak!"
        return f"Your current logging streak is {s} day{'s' if s!=1 else ''}. {cont}"

    # Category breakdown
    if any(w in msg_l for w in ["categor","breakdown","category"]):
        if cur.empty:
            return "No expenses this month yet."
        breakdown = cur.groupby("category")["amount"].sum().sort_values(ascending=False)
        lines = "\n".join(f"- **{c}**: {inr(v)}" for c, v in breakdown.items())
        return f"This month's breakdown:\n{lines}"

    # Forecast
    if any(w in msg_l for w in ["forecast","predict","next month","plan"]):
        return "Head to the **Next-month plan** page for a full AI forecast! I use 3 different models and pick the most accurate one for your spending pattern."

    # Default
    responses = [
        f"Good question! Try asking me: 'How much have I spent?', 'What are my bills?', 'Give me a tip', or 'What's my safe to spend today?'",
        "I'm your WalletWise AI. I can answer questions about your spending, savings, bills, and budget. What would you like to know?",
        f"I'm still learning! Here are things I can help with: spending summary, safe-to-spend, bill reminders, savings advice, and top merchants.",
    ]
    return random.choice(responses)

# ─────────────────────────────────────────── login ──────────────────────────

def enter(u):
    st.session_state.update(uid=u["id"], last=time.time())
    st.rerun()

def login_view():
    st.markdown("""
    <style>
    .stApp{background:linear-gradient(135deg,#EEF2FF 0%,#F5F0FF 50%,#FDF2F8 100%)}
    [data-testid=stSidebar]{display:none}
    </style>""", unsafe_allow_html=True)

    L, R = st.columns([1.2, 1], gap="large")
    with L:
        st.markdown("""
        <div style="padding:28px 8px 16px">
          <div style="font-size:2.1rem;font-weight:900;letter-spacing:-1.5px;color:#0A0F1E;margin-bottom:4px">
            Wallet<span style="background:linear-gradient(135deg,#059669,#10B981);-webkit-background-clip:text;-webkit-text-fill-color:transparent">Wise</span> 💰
          </div>
          <div style="font-size:2.5rem;font-weight:900;letter-spacing:-1.5px;line-height:1.15;color:#0A0F1E;margin-bottom:18px">
            Spend smart,<br><span style="background:linear-gradient(135deg,#059669,#0D9488);-webkit-background-clip:text;-webkit-text-fill-color:transparent">save smarter.</span>
          </div>
          <p style="color:#5C677D;font-size:1rem;margin-bottom:24px;line-height:1.7">
            Track expenses in seconds, never miss a bill, and know exactly how much you can spend — every single day.
          </p>
        </div>""", unsafe_allow_html=True)

        features = [
            ("⚡","Quick-add","Type 'chai 20, auto 80' and you're done"),
            ("🤖","AI Insights","Get smart observations about your habits"),
            ("🔥","Streak Tracker","Build your daily logging habit"),
            ("💬","Finance Chatbot","Ask anything about your money"),
        ]
        fc = st.columns(2)
        for i, (icon, title, desc) in enumerate(features):
            with fc[i % 2]:
                st.markdown(f"""
                <div style="background:rgba(255,255,255,.72);border-radius:16px;padding:14px;margin-bottom:10px;
                     border:1px solid rgba(99,102,241,.15);backdrop-filter:blur(10px)">
                  <div style="font-size:1.4rem">{icon}</div>
                  <div style="font-weight:800;font-size:.92rem;color:#0A0F1E">{title}</div>
                  <div style="font-size:.8rem;color:#6B778C;margin-top:2px">{desc}</div>
                </div>""", unsafe_allow_html=True)

    with R:
        with st.container(border=True):
            t1, t2 = st.tabs(["🔑  Log in", "✨  Sign up"])
            with t1:
                st.markdown("<br>", unsafe_allow_html=True)
                e  = st.text_input("Email", key="le", placeholder="you@email.com")
                p  = st.text_input("Password", type="password", key="lp", placeholder="••••••••")
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("Log in →", type="primary", use_container_width=True):
                    if e and p:
                        u2, msg = db.login(e, p)
                        enter(u2) if u2 else st.error(f"❌ {msg}")
                    else:
                        st.warning("Please fill in both fields.")
                st.markdown("<div style='text-align:center;color:#9CA3AF;margin:10px 0;font-size:.83rem'>— or —</div>", unsafe_allow_html=True)
                if st.button("🚀 Try demo — 12 months of sample data", use_container_width=True):
                    u2, _ = db.login("demo@walletwise.app","demo-account-1")
                    if not u2:
                        db.signup("Demo User","demo@walletwise.app","demo-account-1")
                        u2, _ = db.login("demo@walletwise.app","demo-account-1")
                    with st.spinner("🎨 Preparing demo..."):
                        db.wipe(u2["id"]); db.add_expenses(u2["id"], brain.demo_data(model()))
                        db.set_money(u2["id"], 120000, 15000)
                        td = date.today()
                        for n,a,d_off,ev in [("Electricity",2400,4,1),("Water",380,9,1),("Rent",14000,1,1),
                                              ("Wi-Fi",799,6,1),("Netflix",649,12,1),("Gas cylinder",950,-2,2)]:
                            db.add_bill(u2["id"],n,a,td+timedelta(days=d_off),ev,3)
                    enter(u2)
            with t2:
                st.markdown("<br>", unsafe_allow_html=True)
                ni = st.text_input("Your name", key="sn", placeholder="Priya Sharma")
                e2 = st.text_input("Email", key="se", placeholder="you@email.com")
                p2 = st.text_input("Password (8+ chars)", type="password", key="sp", placeholder="••••••••")
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("Create account →", type="primary", use_container_width=True):
                    if ni and e2 and p2:
                        uid, msg = db.signup(ni, e2, p2)
                        enter(db.user(uid)) if uid else st.error(f"❌ {msg}")
                    else:
                        st.warning("Fill in all fields.")
        st.caption("🔒 Passwords hashed with scrypt. All demo data is synthetic.")

# ─────────────────────────────────────────── dashboard ──────────────────────

def dashboard(u, df):
    t = date.today(); ym = t.strftime("%Y-%m")
    prev_ym = (t.replace(day=1)-timedelta(1)).strftime("%Y-%m")

    if not df.empty:
        df = df.copy()
        df["month"] = df["day"].dt.strftime("%Y-%m")
    cur  = df[df["month"]==ym] if not df.empty else pd.DataFrame()
    spent = float(cur["amount"].sum()) if not cur.empty else 0.0
    same  = float(df[(df["month"]==prev_ym)&(df["day"].dt.day<=t.day)]["amount"].sum()) if not df.empty else 0.0

    bl = db.bills(u["id"])
    due_left  = sum(b["amount"] for b in bl if b["due"][:7]==ym and b["due"]>=str(t))
    days_left = calendar.monthrange(t.year,t.month)[1] - t.day + 1

    hour = time.localtime().tm_hour
    greeting = "Good morning" if hour<12 else ("Good afternoon" if hour<17 else "Good evening")

    st.markdown(f"""
    <div style="font-size:1.85rem;font-weight:900;color:#0A0F1E;letter-spacing:-.5px">{greeting}, {esc(u['name'].split()[0])} 👋</div>
    <div class="mut" style="margin-bottom:16px">{t:%A, %d %B %Y}</div>""", unsafe_allow_html=True)

    alerts = [(b,due_info(b)) for b in bl if due_info(b)[1] in ("bad","warn")]
    if alerts:
        st.markdown('<div class="banner">🔔 <b>Bills need attention:</b> ' +
            " &nbsp;·&nbsp; ".join(f"{esc(b['name'])} {inr(b['amount'])} ({i[2].lower()})" for b,i in alerts)+"</div>",
            unsafe_allow_html=True)

    # ── Onboarding for brand-new accounts ──
    if df.empty and u["income"]==60000 and u["goal"]==10000:
        st.markdown("""<div class="ob-card">
            <div style="font-size:1.9rem;margin-bottom:6px">🎉</div>
            <div style="font-size:1.45rem;font-weight:900;color:#0A0F1E;margin-bottom:4px">Welcome to WalletWise!</div>
            <div style="color:#6B778C;margin-bottom:18px">3 quick steps to get started:</div>
        </div>""", unsafe_allow_html=True)
        c1,c2,c3 = st.columns(3, gap="medium")
        c1.markdown('<div class="ob-step"><span style="font-size:1.4rem">⚙️</span><div><b>Set income & goal</b><br><span style="color:#9CA3AF;font-size:.8rem">Settings →</span></div></div>', unsafe_allow_html=True)
        c2.markdown('<div class="ob-step"><span style="font-size:1.4rem">➕</span><div><b>Log first expense</b><br><span style="color:#9CA3AF;font-size:.8rem">Add Expense →</span></div></div>', unsafe_allow_html=True)
        c3.markdown('<div class="ob-step"><span style="font-size:1.4rem">🔔</span><div><b>Add a bill reminder</b><br><span style="color:#9CA3AF;font-size:.8rem">Bills →</span></div></div>', unsafe_allow_html=True)
        st.markdown('<div style="background:#F0F4FF;border-radius:13px;padding:13px 16px;margin-top:12px;color:#4F46E5;font-style:italic;font-weight:500;text-align:center">💡 "A budget is telling your money where to go instead of wondering where it went." — Dave Ramsey</div>', unsafe_allow_html=True)
        return

    safe = brain.safe_to_spend(u["income"], u["goal"], spent, due_left, days_left)
    budget = max(u["income"]-u["goal"], 1)

    # ── Row 1: Hero + donut + streak ──
    h_col, ring_col, streak_col = st.columns([1.9, 0.85, 0.75], gap="medium")
    with h_col:
        color = "#fff" if safe>=0 else "#FECACA"
        msg = "You're over budget — hold back where you can." if safe<0 else "You can spend this each day for the rest of the month and still hit your savings goal."
        st.markdown(f"""<div class="hero">
            <div class="hl">SAFE TO SPEND TODAY</div>
            <div class="hv" style="color:{color}">{inr(max(safe,0))}</div>
            <div class="hs">{msg}</div>
            <div style="margin-top:9px;opacity:.72;font-size:.8rem">
              ({inr(u['income'])} − {inr(u['goal'])} savings − {inr(spent)} spent − {inr(due_left)} bills) ÷ {days_left} days
            </div></div>""", unsafe_allow_html=True)

    with ring_col:
        used = min((spent+due_left)/budget, 1)
        ring_color = "#4F46E5" if used<0.8 else "#EF4444"
        fig = go.Figure(go.Pie(values=[used,1-used], hole=.78,
            marker_colors=[ring_color,"#E8ECF3"], textinfo="none", sort=False, hoverinfo="skip"))
        fig.add_annotation(text=f"<b>{used:.0%}</b><br><span style='font-size:10px;color:#6B778C'>budget used</span>",
            showarrow=False, font=dict(size=22, family="Plus Jakarta Sans,sans-serif"))
        st.plotly_chart(style_fig(fig,175).update_layout(showlegend=False), use_container_width=True)

    with streak_col:
        s = compute_streak(df)
        today_logged = not df.empty and date.today() in set(df["day"].dt.date.tolist())
        if s>0:
            st.markdown(f"""<div class="sc" style="margin-top:4px">
                <div style="font-size:2rem">🔥</div>
                <div style="font-size:1.9rem;font-weight:900;color:#EA580C">{s}</div>
                <div style="font-weight:700;color:#92400E;font-size:.88rem">Day Streak!</div>
                <div style="font-size:.76rem;color:#B45309;margin-top:3px">{"Logged today ✓" if today_logged else "Log today to continue!"}</div>
            </div>""", unsafe_allow_html=True)
        else:
            st.markdown("""<div class="sc" style="margin-top:4px;border-color:#D1D5DB;background:linear-gradient(135deg,#F9FAFB,#F3F4F6)">
                <div style="font-size:1.8rem">💤</div>
                <div style="font-weight:700;color:#6B778C;font-size:.86rem;margin-top:5px">No streak yet</div>
                <div style="font-size:.76rem;color:#9CA3AF;margin-top:3px">Log today to start!</div>
            </div>""", unsafe_allow_html=True)

    # ── Row 2: KPI cards ──
    st.markdown("<div style='margin-top:12px'></div>", unsafe_allow_html=True)
    k = st.columns(4, gap="medium")
    chg = (spent-same)/same*100 if same else 0
    chg_html = f'<span class="{"up" if chg>0 else "down"}">{"▲" if chg>0 else "▼"} {abs(chg):.0f}% vs last month</span>'
    k[0].markdown(kcard("Spent this month", inr(spent), chg_html, "💳"), unsafe_allow_html=True)
    k[1].markdown(kcard("Budget remaining", inr(budget-spent-due_left), '<span class="mut">after goal & bills</span>', "💰"), unsafe_allow_html=True)
    k[2].markdown(kcard("Urgent bills", str(len(alerts)), f'<span class="mut">{inr(sum(b["amount"] for b,_ in alerts))} total</span>', "⚠️"), unsafe_allow_html=True)
    top_s = cur.groupby("category")["amount"].sum().sort_values(ascending=False) if not cur.empty else pd.Series(dtype=float)
    k[3].markdown(kcard("Top category", top_s.index[0] if len(top_s) else "—", f'<span class="mut">{inr(top_s.iloc[0]) if len(top_s) else ""}</span>', "🏆"), unsafe_allow_html=True)

    # ── AI Insights ──
    tips = ai_insights(df, u, bl)
    if tips:
        st.markdown('<div class="sh">🤖 AI Insights</div>', unsafe_allow_html=True)
        for kind, icon, text in tips:
            css = {"good":"ic-good","warn":"ic-warn","info":"ic-info","up":"ic-warn","down":"ic-good"}.get(kind,"ic-ai")
            st.markdown(f'<div class="ic {css}"><b>{icon}</b> {esc(text)}</div>', unsafe_allow_html=True)

    # ── Charts ──
    ch1, ch2 = st.columns([1.65, 1], gap="large")
    with ch1:
        st.markdown('<div class="sh">Month-by-month spending</div>', unsafe_allow_html=True)
        if not df.empty:
            # Format months as "Oct 2026" to avoid timestamp labels
            m_data = df.groupby(["month","category"])["amount"].sum().reset_index()
            m_data["month_label"] = pd.to_datetime(m_data["month"]).dt.strftime("%b %Y")
            fig_b = px.bar(m_data, x="month_label", y="amount", color="category", color_discrete_map=COL)
            fig_b.update_layout(bargap=.28, xaxis=dict(categoryorder="array", categoryarray=sorted(m_data["month_label"].unique())))
            st.plotly_chart(style_fig(fig_b), use_container_width=True)
        else:
            st.info("No spending history yet.")

    with ch2:
        st.markdown('<div class="sh">This month by category</div>', unsafe_allow_html=True)
        if not cur.empty:
            pie = cur.groupby("category")["amount"].sum().reset_index()
            st.plotly_chart(style_fig(px.pie(pie, values="amount", names="category", hole=.6,
                color="category", color_discrete_map=COL)), use_container_width=True)
        else:
            st.info("No expenses this month yet.")

    # ── Top merchants ──
    st.markdown('<div class="sh">Where it goes most</div>', unsafe_allow_html=True)
    if not df.empty:
        tm = (df.groupby("note").agg(total=("amount","sum"), visits=("amount","size"))
               .sort_values("total", ascending=False).head(6).reset_index())
        if not tm.empty:
            max_v = float(tm["total"].max())
            if max_v > 0:
                st.dataframe(tm.rename(columns={"note":"Merchant"}), hide_index=True, use_container_width=True,
                    column_config={"total": st.column_config.ProgressColumn("Total Spent", format="₹%d", min_value=0, max_value=max_v),
                                   "visits": st.column_config.NumberColumn("Times", format="%d")})
    else:
        st.info("Add expenses to see your top merchants.")

    # ── Spending heatmap (weekly pattern) ──
    if not df.empty and len(df) >= 7:
        st.markdown('<div class="sh">Weekly spending pattern</div>', unsafe_allow_html=True)
        df_h = df.copy()
        df_h["dow"] = df_h["day"].dt.day_name()
        df_h["week"] = df_h["day"].dt.isocalendar().week.astype(str)
        hm = df_h.groupby(["dow","week"])["amount"].sum().reset_index()
        day_order = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
        fig_h = px.density_heatmap(hm, x="week", y="dow", z="amount",
            category_orders={"dow":day_order}, color_continuous_scale="Purples")
        fig_h.update_coloraxes(colorbar_title="₹")
        st.plotly_chart(style_fig(fig_h, 260), use_container_width=True)

# ─────────────────────────────────────────── add expense ────────────────────

def add_page(u, df):
    st.markdown("## ➕ Add Expenses")

    t = date.today(); ym = t.strftime("%Y-%m")
    daily_budget = max((u["income"]-u["goal"])/30, 1)
    today_spent = float(df[df["day"].dt.date==t]["amount"].sum()) if not df.empty else 0.0
    pct = min(today_spent/daily_budget, 1.0)
    bar_col = "#4F46E5" if pct<.7 else ("#F59E0B" if pct<1 else "#EF4444")
    st.markdown(f"""
    <div style="background:#fff;border-radius:16px;padding:15px 20px;margin-bottom:16px;
         border:1px solid #E8ECF3;box-shadow:0 2px 10px rgba(0,0,0,.05)">
      <div style="display:flex;justify-content:space-between;margin-bottom:7px">
        <span style="font-weight:700;color:#0A0F1E">Today's spending</span>
        <span style="font-weight:800;color:{bar_col}">{inr(today_spent)} / {inr(daily_budget)}</span>
      </div>
      <div style="background:#E8ECF3;border-radius:99px;height:7px;overflow:hidden">
        <div style="background:{bar_col};width:{pct*100:.1f}%;height:100%;border-radius:99px"></div>
      </div>
      <div style="font-size:.78rem;color:#9CA3AF;margin-top:5px">Daily budget = monthly budget ÷ 30</div>
    </div>""", unsafe_allow_html=True)

    q, f = st.columns([1.2, 1], gap="large")
    with q:
        with st.container(border=True):
            st.markdown("**⚡ Quick add** &nbsp;<span class='badge'>comma-separated, multiple at once</span>", unsafe_allow_html=True)
            st.caption("Format: `merchant amount` — e.g. `chai 20, zomato 350, auto 80 yesterday`")
            txt = st.text_area("", placeholder="chai 20, zomato 350, auto 80 yesterday", label_visibility="collapsed", height=88)
            items = brain.parse_quick(txt) if txt.strip() else []
            if txt.strip() and not items:
                st.warning("⚠️ Couldn't parse. Use format: `name amount` separated by commas. E.g. `swiggy 250, petrol 500`")
            if items:
                rows = [(str(d), n, a, brain.guess(model(), n)) for d,a,n in items]
                pv = pd.DataFrame(rows, columns=["Date","Merchant","Amount","Category"])
                st.caption(f"✅ Parsed {len(items)} item{'s' if len(items)!=1 else ''}. Edit categories if needed:")
                pv = st.data_editor(pv, hide_index=True, use_container_width=True,
                    column_config={"Category": st.column_config.SelectboxColumn(options=list(COL))})
                if st.button("💾 Save all", type="primary", use_container_width=True, key="qa_save"):
                    db.add_expenses(u["id"], [(r.Date, r.Amount, r.Category, r.Merchant, "UPI") for r in pv.itertuples()])
                    st.success(f"✅ Saved {len(pv)} expense{'s' if len(pv)!=1 else ''}!")
                    st.rerun()

    with f:
        with st.container(border=True):
            st.markdown("**Add single expense**")
            note = st.text_input("Merchant / note", placeholder="Swiggy", key="sn2")
            amt  = st.number_input("Amount (₹)", 0.0, step=10.0, key="sa2")
            sug  = brain.guess(model(), note) if note else "Other"
            cat  = st.selectbox("Category", list(COL), index=list(COL).index(sug))
            d_i  = st.date_input("Date", date.today())
            mode = st.radio("Paid by", ["UPI","Cash","Card"], horizontal=True)
            if st.button("Add →", type="primary", use_container_width=True) and amt>0 and note:
                db.add_expenses(u["id"], [(str(d_i), amt, cat, note.title(), mode)])
                st.success("✅ Added!"); st.rerun()

    st.markdown('<div class="sh">Recent expenses</div>', unsafe_allow_html=True)
    if not df.empty:
        r = df.head(15)
        disp = r.assign(day=r["day"].dt.strftime("%d %b %Y")).rename(
            columns={"day":"Date","note":"Merchant","amount":"Amount"})[["id","Date","Merchant","category","Amount","mode"]]
        st.dataframe(disp, hide_index=True, use_container_width=True)
        x = st.selectbox("Delete entry (by id)", [None]+list(r["id"]))
        if x and st.button("🗑️ Delete", type="secondary"):
            db.delete_expense(u["id"], x); st.rerun()
    else:
        st.info("No expenses yet. Add your first one above!")

# ─────────────────────────────────────────── bills ──────────────────────────

def bills_page(u):
    st.markdown("## 🔔 Bills & Reminders")
    bl = db.bills(u["id"])

    if bl:
        t = date.today(); ym = t.strftime("%Y-%m")
        m_bills = [b for b in bl if b["due"][:7]==ym]
        urgent  = [b for b in bl if due_info(b)[1] in ("bad","warn")]
        total_m = sum(b["amount"] for b in m_bills)
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#EEF2FF,#F5F0FF);border-radius:18px;padding:20px 24px;margin-bottom:18px;border:1px solid rgba(99,102,241,.2)">
          <div style="font-size:.95rem;font-weight:700;color:#4F46E5;margin-bottom:11px">📊 This Month's Bill Overview</div>
          <div style="display:flex;gap:28px;flex-wrap:wrap">
            <div><div style="font-size:1.55rem;font-weight:900;color:#0A0F1E">{inr(total_m)}</div><div style="color:#6B778C;font-size:.8rem">Total this month</div></div>
            <div><div style="font-size:1.55rem;font-weight:900;color:#EF4444">{len(urgent)}</div><div style="color:#6B778C;font-size:.8rem">Urgent / overdue</div></div>
            <div><div style="font-size:1.55rem;font-weight:900;color:#059669">{len(m_bills)-len(urgent)}</div><div style="color:#6B778C;font-size:.8rem">On track</div></div>
          </div>
        </div>""", unsafe_allow_html=True)

    with st.expander("➕ Add a recurring bill"):
        a,b,c,dc = st.columns(4)
        ni = a.text_input("Name", placeholder="Electricity")
        am = b.number_input("Amount (₹)", 0.0, step=50.0)
        du = c.date_input("Next due", date.today()+timedelta(days=7))
        ev = dc.selectbox("Repeats every", [1,2,3,12], format_func=lambda x: f"{x} month{'s' if x>1 else ''}")
        if st.button("Save →", type="primary") and ni:
            db.add_bill(u["id"], ni, am, du, ev, 3); st.rerun()

    if not bl:
        st.info("No bills yet. Add rent, electricity, EMIs above."); return

    st.caption("Reminders appear here and as a dashboard banner.")
    for b in sorted(bl, key=lambda x: x["due"]):
        _, tone, label = due_info(b)
        with st.container(border=True):
            c1,c2,c3,c4 = st.columns([3,1.3,1.5,1.3], vertical_alignment="center")
            c1.markdown(f"<b style='font-size:1.03rem'>{esc(b['name'])}</b> &nbsp;<span class='chip {tone}'>{label}</span>"
                f"<div class='mut'>Due {pd.Timestamp(b['due']):%d %b %Y} · every {b['every']} month(s)</div>", unsafe_allow_html=True)
            c2.markdown(f"<div class='mut'>Expected</div><b style='font-size:1.05rem'>{inr(b['amount'])}</b>", unsafe_allow_html=True)
            paid_amt = c3.number_input("Paid", 0.0, value=float(b["amount"]), step=50.0, key=f"pa{b['id']}", label_visibility="collapsed")
            if c4.button("Mark paid ✓", key=f"pb{b['id']}", type="primary" if tone!="grey" else "secondary", use_container_width=True):
                db.pay_bill(u["id"], b["id"], paid_amt); st.rerun()

# ─────────────────────────────────────────── plan ───────────────────────────

def plan_page(u, df):
    nxt = date.today().replace(day=1)+timedelta(days=32)
    st.markdown(f"## 🔮 Plan for {calendar.month_name[nxt.month]} {nxt.year}")
    plan, met = brain.forecast(df)
    fixed = sum(b["amount"] for b in db.bills(u["id"]) if b["every"]==1)

    if plan is None:
        st.info("📊 Need 5 months of history for AI forecasting. Use the lifestyle planner below — works from day 1!")
        st.markdown('<div class="sh">🧬 Pick your lifestyle</div>', unsafe_allow_html=True)
        preset = st.radio("", list(PRESETS.keys()), horizontal=True, key="pst")
        base = PRESETS[preset].copy()
        st.markdown('<div class="sh">Fine-tune the amounts</div>', unsafe_allow_html=True)
        st.caption("Drag to match your habits:")
        adjusted = {}
        cols = st.columns(4)
        for i,(cat,val) in enumerate(base.items()):
            with cols[i%4]:
                adjusted[cat] = st.slider(cat, 0, val*3, val, 100, format="₹%d", key=f"sl_{cat}")
        total = sum(adjusted.values()); left = u["income"]-total
        st.markdown("<br>", unsafe_allow_html=True)
        k1,k2,k3 = st.columns(3, gap="medium")
        k1.markdown(kcard("Planned spend", inr(total), '<span class="mut">sum of categories</span>', "📋"), unsafe_allow_html=True)
        k2.markdown(kcard("Your income",   inr(u["income"]), '<span class="mut">set in Settings</span>', "💰"), unsafe_allow_html=True)
        k3.markdown(kcard("Left to save",  inr(left), f'<span class="{"down" if left>=u["goal"] else "up"}">goal {inr(u["goal"])}</span>', "🎯"), unsafe_allow_html=True)
        fig = go.Figure(go.Bar(x=list(adjusted.keys()), y=list(adjusted.values()),
            marker_color=[COL.get(k,"#999") for k in adjusted],
            text=[inr(v) for v in adjusted.values()], textposition="outside"))
        st.markdown('<div class="sh">Your personalised budget</div>', unsafe_allow_html=True)
        st.plotly_chart(style_fig(fig,340), use_container_width=True)
        if left < u["goal"]:
            st.warning(f"⚠️ Plan leaves {inr(left)} — below your {inr(u['goal'])} goal. Trim Shopping or Entertainment.")
        else:
            st.success(f"✅ Great plan! You'll save {inr(left)} — {inr(left-u['goal'])} above your goal.")
        return

    if fixed:
        plan = plan[plan["category"]!="Bills"]
        plan = pd.concat([plan, pd.DataFrame([{"category":"Bills","forecast":fixed,"low":fixed,"high":fixed,
            "why":"Exact from Bills page (monthly)"}])]).sort_values("forecast",ascending=False)

    tot = plan["forecast"].sum()
    a,b,c = st.columns(3, gap="medium")
    a.markdown(kcard("Recommended spend", inr(tot), '<span class="mut">AI forecast</span>', "🤖"), unsafe_allow_html=True)
    b.markdown(kcard("Your income", inr(u["income"]), '<span class="mut">from Settings</span>', "💰"), unsafe_allow_html=True)
    left = u["income"]-tot
    c.markdown(kcard("Left to save", inr(left), f'<span class="{"down" if left>=u["goal"] else "up"}">goal {inr(u["goal"])}</span>', "🎯"), unsafe_allow_html=True)

    fig = go.Figure(go.Bar(x=plan["category"], y=plan["forecast"],
        marker_color=[COL.get(k,"#999") for k in plan["category"]],
        error_y=dict(type="data",symmetric=False,array=plan["high"]-plan["forecast"],
                     arrayminus=plan["forecast"]-plan["low"],color="#0A0F1E"),
        text=[inr(v) for v in plan["forecast"].round()], textposition="outside"))
    st.markdown('<div class="sh">Forecast per category (with error range)</div>', unsafe_allow_html=True)
    st.plotly_chart(style_fig(fig,370), use_container_width=True)
    st.dataframe(plan.assign(forecast=plan["forecast"].round(),low=plan["low"].round(),high=plan["high"].round())
        .rename(columns={"category":"Category","forecast":"Forecast ₹","low":"Low ₹","high":"High ₹","why":"Why"}),
        hide_index=True, use_container_width=True)

    base_e = met["mae"]["Same as last month"]; best_e = met["mae"][met["best"]]
    with st.container(border=True):
        st.markdown("**🧪 Accuracy check** &nbsp;<span class='badge'>tested on your real data</span>", unsafe_allow_html=True)
        st.write("Errors per category: "+" · ".join(f"**{k}** {inr(v)}" for k,v in met["mae"].items())+
            f". Best: **{met['best']}**"+(f", {1-best_e/base_e:.0%} better than naïve baseline." if best_e<base_e else " (simple baseline wins)."))

# ─────────────────────────────────────────── chatbot page ───────────────────

def chat_page(u, df):
    st.markdown("## 💬 Finance Assistant")
    st.caption("Ask me anything about your spending, budget, bills, or savings tips.")

    bl = db.bills(u["id"])

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = [
            ("bot", f"Hey {u['name'].split()[0]}! 👋 I'm your WalletWise assistant. Ask me anything — try 'How much have I spent?', 'What are my bills?', or 'Give me a savings tip'.")
        ]

    # Display chat
    st.markdown('<div class="chat-wrap">', unsafe_allow_html=True)
    for role, msg in st.session_state.chat_history:
        css = "chat-msg-user" if role=="user" else "chat-msg-bot"
        prefix = "" if role=="user" else "🤖 "
        st.markdown(f'<div class="{css}">{prefix}{esc(msg)}</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Input row
    col_in, col_btn = st.columns([5, 1])
    with col_in:
        user_msg = st.text_input("", placeholder="Ask me anything about your finances...",
                                  label_visibility="collapsed", key="chat_input")
    with col_btn:
        send = st.button("Send →", type="primary", use_container_width=True)

    if send and user_msg.strip():
        reply = chatbot_reply(user_msg.strip(), df, u, bl)
        st.session_state.chat_history.append(("user", user_msg.strip()))
        st.session_state.chat_history.append(("bot", reply))
        # Keep history manageable
        if len(st.session_state.chat_history) > 30:
            st.session_state.chat_history = st.session_state.chat_history[-28:]
        st.rerun()

    # Quick prompts
    st.markdown('<div class="sh">Quick questions</div>', unsafe_allow_html=True)
    prompts = ["How much have I spent this month?", "What bills are due?", "Am I on track to save?",
               "Give me a money tip", "Where do I spend the most?", "What's my safe to spend today?"]
    pc = st.columns(3)
    for i, prompt in enumerate(prompts):
        with pc[i % 3]:
            if st.button(prompt, key=f"qp_{i}", use_container_width=True):
                reply = chatbot_reply(prompt, df, u, bl)
                st.session_state.chat_history.append(("user", prompt))
                st.session_state.chat_history.append(("bot", reply))
                st.rerun()

    if st.button("🗑️ Clear chat", type="secondary"):
        st.session_state.chat_history = []
        st.rerun()

# ─────────────────────────────────────────── settings ───────────────────────

def settings_page(u):
    st.markdown("## ⚙️ Settings")
    with st.container(border=True):
        st.markdown("**💰 Income & Savings Goal**")
        inc = st.number_input("Monthly income (₹)", 0.0, value=float(u["income"]), step=1000.0)
        gol = st.number_input("Monthly savings goal (₹)", 0.0, value=float(u["goal"]), step=500.0)
        if gol > inc: st.warning("⚠️ Goal exceeds income.")
        if st.button("Save →", type="primary", use_container_width=True):
            db.set_money(u["id"], inc, gol)
            st.success("✅ Saved! Safe-to-spend is updated."); st.rerun()
    st.markdown("<br>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("**🗑️ Danger Zone**")
        st.caption("Permanently deletes all your expenses and bills.")
        if st.button("Clear all my data", type="secondary"):
            db.wipe(u["id"]); st.success("All data cleared."); st.rerun()

# ─────────────────────────────────────────── router ─────────────────────────

if "uid" in st.session_state and time.time()-st.session_state.get("last",0) > 3600:
    st.session_state.clear()

if "uid" not in st.session_state:
    login_view(); st.stop()

st.session_state.last = time.time()
u  = db.user(st.session_state.uid)
df = db.expenses_df(u["id"])

with st.sidebar:
    st.markdown('<div class="brand">Wallet<span>Wise</span> 💰</div>', unsafe_allow_html=True)
    page = st.radio("nav",
        ["📊  Dashboard","➕  Add expense","🔔  Bills","🔮  Next-month plan","💬  Chatbot","⚙️  Settings"],
        label_visibility="collapsed")
    st.markdown("<br>", unsafe_allow_html=True)
    if not df.empty:
        ym2 = date.today().strftime("%Y-%m")
        cs  = float(df[df["day"].dt.strftime("%Y-%m")==ym2]["amount"].sum())
        st.markdown(f"""<div style="background:rgba(99,102,241,.12);border-radius:12px;padding:11px 14px;margin-bottom:12px;border:1px solid rgba(99,102,241,.2)">
            <div style="font-size:.72rem;font-weight:700;opacity:.7;text-transform:uppercase;letter-spacing:.5px">This month</div>
            <div style="font-size:1.35rem;font-weight:900;margin-top:2px">{inr(cs)}</div>
        </div>""", unsafe_allow_html=True)
    st.markdown(f"""<div style="margin-bottom:12px">
        <div style="font-weight:800;font-size:.93rem">{esc(u['name'])}</div>
        <div style="opacity:.6;font-size:.76rem">{esc(u['email'])}</div>
    </div>""", unsafe_allow_html=True)
    if st.button("Log out", use_container_width=True):
        st.session_state.clear(); st.rerun()

pn = page.split("  ")[1]
{"Dashboard": lambda: dashboard(u,df),
 "Add expense": lambda: add_page(u,df),
 "Bills": lambda: bills_page(u),
 "Next-month plan": lambda: plan_page(u,df),
 "Chatbot": lambda: chat_page(u,df),
 "Settings": lambda: settings_page(u)}[pn]()
