"""Sakta dashboard for the demo. Run:  streamlit run dashboard.py

Shows only counts and scam types, never message text or user names.
"""

import sqlite3
from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st

import storage

TYPE_NAMES = {
    "fake_bank": "Fake bank",
    "fake_authority": "Fake police",
    "fake_loan": "Fake loan",
    "prize": "Fake prize",
    "relative": "Fake relative",
    "phishing_link": "Fake website link",
    "reported_number": "Reported number",
    "investment": "Fake investment",
    "job_offer": "Fake job offer",
    "marketplace": "Marketplace scam",
    "other": "Other",
}

st.set_page_config(page_title="Sakta", layout="wide")

conn = storage.connect()
checks = pd.read_sql("SELECT ts, risk, type, input FROM checks", conn)
users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
reports = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]

now = datetime.now(timezone.utc)
today = now.strftime("%Y-%m-%d")
week_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")

st.title("Sakta: scams caught")

today_checks = checks[checks.ts.str.startswith(today)]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Checks today", len(today_checks))
c2.metric("Scams caught today", int((today_checks.risk == "danger").sum()))
c3.metric("People using Sakta", users)
c4.metric("Scams reported by users", reports)

st.subheader("Top scam tricks this week")
week_danger = checks[(checks.ts >= week_ago) & (checks.risk == "danger")]
if week_danger.empty:
    st.info("No scams caught yet this week.")
else:
    top = week_danger.type.map(lambda x: TYPE_NAMES.get(x, x)).value_counts().head(3)
    st.bar_chart(top, horizontal=True)

st.subheader("Latest checks")
latest = checks.tail(10).iloc[::-1].copy()
latest["risk"] = latest.risk.map({"danger": "Danger", "unsure": "Not sure"})
latest["type"] = latest.type.map(lambda x: TYPE_NAMES.get(x, x))
latest.columns = ["Time (UTC)", "Result", "Scam type", "Sent as"]
st.dataframe(latest, width="stretch", hide_index=True)

if st.button("Refresh"):
    st.rerun()
