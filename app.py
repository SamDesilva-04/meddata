"""MHL MEDDATA — entry point.

Pipeline: Dashboard → Patient (MRN) → biomarker data → Groq API → human language → display.
Run: python -m streamlit run app.py
"""
import streamlit as st

st.set_page_config(
    page_title="MHL MEDDATA",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="auto",  # collapsed on mobile, expanded on desktop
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
            _p(clinician.cohort,          t("cohort"),          "📊", "cohort"),
            _p(clinician.pending_reviews, "Pending reviews",     "📝", "reviews"),
            _p(clinician.patient360,      t("patient360"),      "🩺", "p360"),
            _p(clinician.messaging,       "Secure Messaging",   "🔒", "messages"),
            _p(clinician.add_report,      t("new_report"),      "📄", "report"),
        ],
        "admin": [
            _p(clinician.cohort,          t("cohort"),          "📊", "cohort"),
            _p(clinician.pending_reviews, "Pending reviews",     "📝", "reviews"),
            _p(clinician.patient360,      t("patient360"),      "🩺", "p360"),
            _p(clinician.messaging,       "Secure Messaging",   "🔒", "messages"),
            _p(admin.console,             t("admin"),           "⚙️", "admin"),
            _p(clinician.add_report,      t("new_report"),      "📄", "report"),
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
        ui.dark_mode_toggle()
        if user["role"] == "clinician":
            ui.shortcuts_panel()
        st.divider()
        if st.button(t("signout"), use_container_width=True):
            try:
                import s3_logger
                s3_logger.log_event("logout", user.get("email", ""), role=user.get("role", ""))
                db.log_audit(user.get("email", ""), "logout")
            except Exception:
                pass
            st.session_state.clear(); st.rerun()
        _ai_ok  = bool(agents._active_provider)
        _dot    = "#1E9E6A" if _ai_ok else "#F4A925"
        _ai_lbl = agents._active_provider if _ai_ok else "AI · connecting…"
        st.markdown(
            f"<div style='font-size:11px;color:#8A9BA8;margin-top:.3rem;line-height:1.9'>"
            f"<span style='display:inline-block;width:7px;height:7px;border-radius:50%;"
            f"background:{_dot};vertical-align:middle;margin-right:5px'></span>"
            f"{ui.esc(_ai_lbl)}<br>"
            f"<span style='margin-left:12px'>💾 {ui.esc(db.backend())}</span></div>"
            f"<div style='margin-top:.6rem'>{ui.accred_badges()}</div>"
            f"<div style='font-size:9.5px;color:#B0BEC5;margin-top:.35rem;"
            f"letter-spacing:.06em;text-transform:uppercase;font-weight:600'>"
            f"MHL MEDDATA &nbsp;v{ui.esc(config.VERSION)}</div>",
            unsafe_allow_html=True,
        )

    _dark = st.session_state.get("dark_mode", False)
    st.logo(ui.tekno_logo_uri(_dark), size="large")
    nav = st.navigation(pages, position="sidebar")
    nav.run()
    ui.footer()
