"""db.py - SQLite storage: users (scrypt-hashed passwords), expenses, bills. Every query filters by user_id."""
import os, sqlite3, hashlib, secrets, time
from datetime import date
import pandas as pd

DB = os.environ.get("SPEND_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "spend.db"))

def con():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

def init():
    with con() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, salt BLOB, pw BLOB,
            income REAL DEFAULT 60000, goal REAL DEFAULT 10000, fails INTEGER DEFAULT 0, locked REAL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS expenses(id INTEGER PRIMARY KEY, user_id INT, day TEXT, amount REAL, category TEXT, note TEXT, mode TEXT);
        CREATE TABLE IF NOT EXISTS bills(id INTEGER PRIMARY KEY, user_id INT, name TEXT, amount REAL, due TEXT, every INT DEFAULT 1, remind INT DEFAULT 3);
        CREATE INDEX IF NOT EXISTS ix_exp ON expenses(user_id, day);""")

def _hash(pw, salt):  # scrypt = slow, salted hash; plaintext passwords are never stored
    return hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)

def signup(name, email, pw):
    email = email.strip().lower()
    if "@" not in email or len(pw) < 8: return None, "Use a valid email and a password of 8+ characters."
    salt = secrets.token_bytes(16)
    try:
        with con() as c: cur = c.execute("INSERT INTO users(name,email,salt,pw) VALUES(?,?,?,?)", (name.strip() or "Friend", email, salt, _hash(pw, salt)))
    except sqlite3.IntegrityError: return None, "That email is already registered."
    return cur.lastrowid, "ok"

def login(email, pw):
    with con() as c:
        u = c.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
        if not u: return None, "Wrong email or password."
        if u["locked"] > time.time(): return None, f"Too many attempts. Try again in {int((u['locked']-time.time())//60)+1} min."
        if secrets.compare_digest(_hash(pw, u["salt"]), u["pw"]):
            c.execute("UPDATE users SET fails=0 WHERE id=?", (u["id"],)); return dict(u), "ok"
        fails = u["fails"] + 1
        c.execute("UPDATE users SET fails=?, locked=? WHERE id=?", (0 if fails >= 5 else fails, time.time()+300 if fails >= 5 else 0, u["id"]))
    return None, "Wrong email or password."

def user(uid):
    with con() as c: return dict(c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone())

def set_money(uid, income, goal):
    with con() as c: c.execute("UPDATE users SET income=?, goal=? WHERE id=?", (income, goal, uid))

def add_expenses(uid, rows):  # rows: (day, amount, category, note, mode)
    with con() as c: c.executemany("INSERT INTO expenses(user_id,day,amount,category,note,mode) VALUES(?,?,?,?,?,?)", [(uid, *r) for r in rows])

def delete_expense(uid, eid):
    with con() as c: c.execute("DELETE FROM expenses WHERE id=? AND user_id=?", (eid, uid))

def expenses_df(uid):
    with con() as c:
        return pd.read_sql("SELECT id, day, amount, category, note, mode FROM expenses WHERE user_id=? ORDER BY day DESC, id DESC", c, params=(uid,), parse_dates=["day"])

def bills(uid):
    with con() as c: return [dict(r) for r in c.execute("SELECT * FROM bills WHERE user_id=? ORDER BY due", (uid,))]

def add_bill(uid, name, amount, due, every, remind):
    with con() as c: c.execute("INSERT INTO bills(user_id,name,amount,due,every,remind) VALUES(?,?,?,?,?,?)", (uid, name, amount, str(due), every, remind))

def pay_bill(uid, bid, amount):
    """Mark paid: creates an expense and moves the due date to the next cycle."""
    with con() as c:
        b = c.execute("SELECT * FROM bills WHERE id=? AND user_id=?", (bid, uid)).fetchone()
        if not b: return
        c.execute("INSERT INTO expenses(user_id,day,amount,category,note,mode) VALUES(?,?,?,?,?,?)", (uid, str(date.today()), amount, "Bills", b["name"], "UPI"))
        nxt = (pd.Timestamp(b["due"]) + pd.DateOffset(months=b["every"])).date()
        c.execute("UPDATE bills SET due=? WHERE id=?", (str(nxt), bid))

def wipe(uid):
    with con() as c:
        for t in ("expenses", "bills"): c.execute(f"DELETE FROM {t} WHERE user_id=?", (uid,))
