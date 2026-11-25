"""MHL MEDDATA — entry point.

Pipeline: Dashboard → Patient (MRN) → biomarker data → Groq API → human language → display.
Run: python -m streamlit run app.py
"""
import streamlit as st

st.set_page_config(
    page_title="MHL MEDDATA",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

import agents, config, db, i18n, ui
from i18n import t

ui.theme()

if config.DEMO_SEED:
    db.seed()

user = st.session_state.get("user")

# ── Auth gate ──────────────────────────────────────────────────
# Use st.empty() so we can explicitly clear the auth columns before
# the main app renders — prevents the two-column ghost overlay bug.
_auth_slot = st.empty()

if not user:
    with _auth_slot.container():
        st.markdown(
            "<style>[data-testid='stHeader']{display:none}.block-container{padding-top:1.5rem}</style>",
            unsafe_allow_html=True,
        )
        from views.auth import show
        show()
        ui.footer()

else:
    _auth_slot.empty()  # wipe the slot so auth columns never bleed through
    from views import admin, clinician, family, patient

    def _p(fn, title, icon, path):
        return st.Page(fn, title=title, icon=icon, url_path=path)

    MENU = {
        "patient": [
            _p(patient.my_health,  t("my_health"),    "🫀", "health"),
            _p(patient.ask,        "Ask AI",           "💬", "ask"),
            _p(patient.medicines,  t("medicines"),     "💊", "medicines"),
            _p(patient.inbox,      t("inbox"),         "📬", "inbox"),
            _p(patient.add_report, t("new_report"),    "📄", "report"),
            _p(patient.notes,      t("notes"),         "🎙️", "notes"),
        ],
        "clinician": [
            _p(clinician.cohort,    t("cohort"),          "📊", "cohort"),
            _p(clinician.patient360, t("patient360"),     "🩺", "p360"),
            _p(clinician.messaging, "Secure Messaging",   "🔒", "messages"),
            _p(clinician.add_report, t("new_report"),     "📄", "report"),
        ],
        "admin": [
            _p(clinician.cohort,    t("cohort"),          "📊", "cohort"),
            _p(clinician.patient360, t("patient360"),     "🩺", "p360"),
            _p(clinician.messaging, "Secure Messaging",   "🔒", "messages"),
            _p(admin.console,       t("admin"),           "⚙️", "admin"),
            _p(clinician.add_report, t("new_report"),     "📄", "report"),
        ],
        "family": [
            _p(family.family_home, "Dad's Health", "👨‍👦", "family"),
        ],
    }

    pages = MENU.get(user["role"], MENU["patient"])

    with st.sidebar:
        st.markdown(
            f"<div><b>{ui.esc(user['name'])}</b><br>"
            f"<span class='muted'>{t('r_' + user['role'])}</span></div>",
            unsafe_allow_html=True,
        )
        if user["role"] in ("patient", "family"):
            pid = user.get("patient_id", "")
            unread = db.unread_count(pid) if pid else 0
            if unread:
                st.markdown(
                    f"<div class='muted'>📬 {unread} unread message{'s' if unread > 1 else ''}</div>",
                    unsafe_allow_html=True,
                )
        st.divider()
        st.caption(t("language")); i18n.picker()
        st.divider()
        if st.button(t("signout"), use_container_width=True):
            st.session_state.clear(); st.rerun()
        st.caption(f"Storage: {db.backend()}")
        st.caption(f"AI: {agents.status()}")
        if agents.last_error():
            st.caption(f"⚠️ {agents.last_error()}")

    st.logo(ui.mark_uri(), size="large")
    nav = st.navigation(pages, position="top")
    nav.run()
    ui.footer()
