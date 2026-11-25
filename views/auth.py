"""Login / sign-up page."""
import streamlit as st
import config, db, i18n, ui
from i18n import t

DEMO_USERS = [
    ("ashwath@mhl.test",     "Ashwath Kumar",  "patient",   "MRN1"),
    ("adarsh@mhl.test",      "Adarsh Kumar",   "family",    "MRN1"),
    ("demo.doctor@mhl.test", "Dr. Priya Nair", "clinician", ""),
    ("admin@mhl.test",       "Admin",          "admin",     ""),
]
DEMO_PASSWORD = "demo1234"

def _hero() -> str:
    strips = (ui.range_strip("HbA1c", 7.1, "%", 4.0, 5.6, "abnormal", "· up 15%")
              + ui.range_strip("LDL Cholesterol", 128, "mg/dL", None, 100, "abnormal", "· down 10%")
              + ui.range_strip("eGFR", 65, "mL/min/1.73m²", 60, 90, "borderline", "· stable"))
    feats = [("P", "Patients see every result against its range, with plain-language AI guidance."),
             ("C", "Clinicians triage a whole cohort and open a 360° view in one click."),
             ("A", "Secure inbox: doctors send confidential messages directly to patients.")]
    f = "".join(f"<div class='feat'><span class='i'>{a}</span><span>{b}</span></div>" for a, b in feats)
    accred = ui.accred_badges(light=True)
    return (f"<div class='hero'>{ui.logo(light=True, size=40)}"
            f"<h1>Your lab results, told as a story over time.</h1>"
            f"<p>{ui.esc(config.TAGLINE)}</p>"
            f"<div style='margin:.6rem 0 1.2rem'>{accred}</div>"
            f"<div style='margin:0 0 1.2rem'>{strips}</div>{f}</div>")

def _login(email: str, pw: str):
    u = db.verify_user(email, pw)
    if u:
        st.session_state["user"] = u; st.rerun()
    else:
        st.error("Email or password is incorrect.")

def show():
    left, right = st.columns([1.35, 1], gap="large")
    left.markdown(_hero(), unsafe_allow_html=True)
    with right:
        i18n.picker()
        tab_in, tab_up = st.tabs([t("signin"), t("signup")])
        with tab_in:
            with st.form("login"):
                e = st.text_input(t("email")); p = st.text_input(t("password"), type="password")
                if st.form_submit_button(t("signin"), type="primary", use_container_width=True):
                    _login(e, p)
            st.markdown("<div class='muted' style='margin:.8rem 0 .3rem'>Demo accounts · password: demo1234</div>", unsafe_allow_html=True)
            cols = st.columns(4)
            labels = [t("r_patient"), t("r_family"), t("r_clinician"), t("r_admin")]
            for c, (em, _n, _r, _p), lbl in zip(cols, DEMO_USERS, labels):
                if c.button(lbl, key=f"demo_{_r}", use_container_width=True):
                    _login(em, DEMO_PASSWORD)
        with tab_up:
            with st.form("signup"):
                n = st.text_input(t("name")); e = st.text_input(t("email"), key="su_e")
                role = st.selectbox(t("role"), ["patient", "clinician"], format_func=lambda r: t(f"r_{r}"))
                pid = st.text_input(t("pid"), help="Printed on your lab report. Required for patient accounts.")
                p = st.text_input(t("password"), type="password", key="su_p")
                if st.form_submit_button(t("signup"), type="primary", use_container_width=True):
                    ok, msg = db.create_user(e, p, n, role, pid)
                    (st.success if ok else st.error)(msg + (" Sign in to continue." if ok else ""))
            st.caption("Clinician accounts are reviewed by an admin before full data access is granted.")
