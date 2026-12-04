# WalletWise 💰 — Smart Personal Finance Tracker

## Run
```
pip install -r requirements.txt
streamlit run app.py
```
Click **Try demo account** on the login page (loads 12 months of synthetic data, 6 bills, income and savings goal).

## Features
- **Safe-to-spend** — know exactly what you can spend each day
- **Quick-add** — type `chai 20, auto 80, zomato 450 yesterday` and it's logged
- **AI Insights** — smart observations about your spending habits
- **Finance Chatbot** — ask anything about your money
- **Streak tracker** — build your daily logging habit
- **Bill reminders** — never miss a payment
- **Next-month plan** — AI forecast or lifestyle-preset planner from day 1

## 5-minute demo script
1. **Login page** — click *Try demo account* (loads 12 months of data).
2. **Dashboard** — Safe-to-spend today, AI insights, streak, KPI cards, charts, heatmap.
3. **Add expense** — type `chai 20, auto 80, zomato 450 yesterday` in Quick add, check categories, Save all.
4. **Bills** — Gas cylinder is overdue; click *Mark paid* and watch the due date advance.
5. **Next-month plan** — AI forecast with error bars and accuracy check.
6. **Chatbot** — ask "How much have I spent?" or "Give me a tip".
7. **Settings** — change income; go back to Dashboard and watch Safe-to-spend update.

## How it works
- `db.py` — SQLite: users (scrypt hash), expenses, bills. Every query filters by `user_id`.
- `brain.py` — quick-add parser, forecast (3 models + backtest), safe-to-spend formula, demo data.
- `spending.py` — TF-IDF + Logistic Regression merchant categoriser.
- `app.py` — Streamlit + Plotly + custom CSS interface.

## Honest limitations
- All demo data is synthetic. Do not use real bank data in a demo.
- Streamlit cannot send notifications while closed; reminders appear in-app only.
- Forecast needs 5 months of history; below that, the lifestyle planner is shown.
