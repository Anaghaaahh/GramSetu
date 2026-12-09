import streamlit as st
from rules import RED_FLAG_SYMPTOMS
from triage import triage, DISCLAIMER
import db

db.init_db()

st.set_page_config(page_title="GramSetu", page_icon="🩺")
st.title("GramSetu: village health assistant")
st.caption(DISCLAIMER)
page = st.sidebar.radio("Go to", ["Assess patient", "Village dashboard"])
if page == "Village dashboard":
    import dashboard
    dashboard.render()
    st.stop()

COMMON = ["fever", "cough", "headache", "body ache", "vomiting", "diarrhea",
          "sore throat", "rash", "weakness", "stomach pain"]
options = sorted(set(COMMON) | RED_FLAG_SYMPTOMS)

language = st.selectbox("Language", ["Marathi", "Hindi", "English"])
name = st.text_input("Patient name (use a fake name for demos)")
village = st.text_input("Village", value="Demo Village")

col1, col2 = st.columns(2)
age = col1.number_input("Age (years)", min_value=0.0, max_value=110.0, value=30.0, step=0.5)
days = col2.number_input("Days of symptoms", min_value=0, max_value=60, value=1)

symptoms = st.multiselect("Symptoms", options)

with st.expander("Optional readings (leave 0 if not measured)"):
    temp = st.number_input("Temperature (°C)", min_value=0.0, max_value=45.0, value=0.0, step=0.1)
    sys_bp = st.number_input("BP systolic", min_value=0, max_value=300, value=0)
    dia_bp = st.number_input("BP diastolic", min_value=0, max_value=200, value=0)

if st.button("Assess", type="primary"):
    if not symptoms:
        st.warning("Please select at least one symptom.")
    else:
        with st.spinner("Assessing..."):
            r = triage(
                symptoms, age, days,
                temp_c=temp or None,
                systolic=sys_bp or None,
                diastolic=dia_bp or None,
                language=language,
            )
        st.session_state["result"] = r
        st.session_state["inputs"] = dict(
            name=name, village=village, age=age, days=days,
            symptoms=symptoms, temp=temp or None,
            sys_bp=sys_bp or None, dia_bp=dia_bp or None, language=language,
        )
        st.session_state["saved"] = False

r = st.session_state.get("result")
if r:
    if r.level == "urgent":
        st.error("URGENT: go to a hospital now")
    elif r.level == "visit_clinic":
        st.warning("Visit a clinic within 1 to 2 days")
    else:
        st.success("Home care is likely fine; watch for changes")

    st.subheader("Advice")
    st.write(r.advice_local)
    with st.expander("English version and reasons"):
        st.write(r.advice)
        for reason in r.reasons:
            st.write("-", reason)
    if r.follow_up_days:
        st.info(f"Recheck in {r.follow_up_days} day(s) if not better.")

    if st.session_state.get("saved"):
        st.success("Visit saved.")
    elif st.button("Save visit"):
        inp = st.session_state["inputs"]
        if not inp["name"].strip():
            st.warning("Enter a patient name to save this visit.")
        else:
            pid = db.get_or_create_person(
                inp["name"].strip(), inp["age"], inp["village"].strip(), inp["language"]
            )
            db.add_visit(pid, inp["symptoms"], inp["days"], inp["temp"],
                         inp["sys_bp"], inp["dia_bp"], r.level, r.advice_local)
            if r.follow_up_days:
                db.add_reminder(pid, r.follow_up_days,
                                "Recheck: " + ", ".join(inp["symptoms"]))
            st.session_state["saved"] = True
            st.success("Visit saved.")

st.divider()
with st.expander("Recent visits"):
    st.dataframe(db.get_visits(), use_container_width=True)
with st.expander("Reminders due in the next 7 days"):
    st.dataframe(db.get_due_reminders(), use_container_width=True)