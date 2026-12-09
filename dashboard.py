# dashboard.py: village-level view for health center staff (simulated data).
import pandas as pd
import plotly.express as px
import streamlit as st

import db

ALERT_THRESHOLD = 5      # cases of one symptom in one village...
ALERT_WINDOW_DAYS = 3    # ...within this many recent days triggers an alert


def load_visits():
    with db.get_conn() as conn:
        df = pd.read_sql_query(
            """SELECT v.visit_date, v.symptoms, v.level, p.village
               FROM visits v JOIN people p ON p.id = v.person_id""",
            conn,
        )
    df["visit_date"] = pd.to_datetime(df["visit_date"])
    return df


def render():
    st.title("Village health dashboard")
    st.caption("All data shown here is simulated for demonstration.")

    df = load_visits()
    if df.empty:
        st.info("No visits yet. Run seed_data.py or save some visits first.")
        return

    # One row per symptom so we can count each symptom separately
    ex = df.assign(symptom=df["symptoms"].str.split(", ")).explode("symptom")

    # Outbreak alert rule (plain rules, no AI)
    cutoff = pd.Timestamp.today().normalize() - pd.Timedelta(days=ALERT_WINDOW_DAYS - 1)
    recent = ex[ex["visit_date"] >= cutoff]
    counts = recent.groupby(["village", "symptom"]).size().reset_index(name="cases")
    alerts = counts[counts["cases"] >= ALERT_THRESHOLD]

    if alerts.empty:
        st.success("No outbreak alerts right now.")
    else:
        for _, a in alerts.iterrows():
            st.error(
                f"ALERT: {a['cases']} cases of {a['symptom']} in {a['village']} "
                f"in the last {ALERT_WINDOW_DAYS} days. Health center should check."
            )

    c1, c2, c3 = st.columns(3)
    c1.metric("Total visits", len(df))
    c2.metric("Villages", df["village"].nunique())
    c3.metric("Urgent cases", int((df["level"] == "urgent").sum()))

    by_village = df.groupby("village").size().reset_index(name="visits")
    st.plotly_chart(px.bar(by_village, x="village", y="visits", title="Visits per village"))

    top = ex.groupby("symptom").size().reset_index(name="cases").sort_values("cases", ascending=False)
    st.plotly_chart(px.bar(top, x="symptom", y="cases", title="Most common symptoms"))

    daily = df.groupby(["visit_date", "village"]).size().reset_index(name="visits")
    st.plotly_chart(px.line(daily, x="visit_date", y="visits", color="village", title="Daily visits"))