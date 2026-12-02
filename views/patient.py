"""Patient views: health dashboard, AI chat, add report, notes, inbox."""
from datetime import date as _date
import streamlit as st
import analytics, charts, db, i18n, ui
from i18n import t
from report import build_pdf, build_clinical_pdf
from views import shared as S
from views.messages import patient_inbox


def _pid() -> str:
    return S.user()["patient_id"]

def _empty():
    st.markdown(f"<div class='card tint'><b>{t('no_data')}</b><br><span class='muted'>"
                f"Use \"{t('new_report')}\" in the menu above.</span></div>", unsafe_allow_html=True)


_SOS_CSS = """<style>
/* SOS button — first horizontal block, last column button = red */
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:first-of-type
  > div:last-child [data-testid="stButton"] > button {
    background: #E4572E !important;
    color: #fff !important;
    border-color: #C03A1E !important;
}
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:first-of-type
  > div:last-child [data-testid="stButton"] > button:hover {
    background: #C03A1E !important;
    border-color: #B02E10 !important;
}
</style>"""


def my_health():
    u, pid = S.user(), _pid()
    df, rows = S.load(pid)
    unread = db.unread_count(pid)
    badge = f" 🔴 {unread}" if unread else ""

    # Inject SOS red-button CSS
    st.markdown(_SOS_CSS, unsafe_allow_html=True)

    # Header row + action buttons
    h_col, mc_col, sos_col = st.columns([3.5, 1.5, 1.6])
    with h_col:
        st.markdown(
            f"<h1 style='margin-bottom:.1rem'>Hello, {ui.esc(u['name'].split()[0])}</h1>"
            f"<div class='muted'>Patient ID / MRN: <b>{ui.esc(pid)}</b>{badge}</div>",
            unsafe_allow_html=True,
        )
    with mc_col:
        with st.popover("📞 Nearest Medical Centre", use_container_width=True):
            st.markdown("#### 🔬 Micro Health Laboratories")
            st.markdown("*CAP & JCI (USA) Accredited*")
            st.markdown("Kozhikode, Kerala · Dubai · Doha")
            st.link_button("📋 Book a test at MHL", "https://microhealthcare.com", use_container_width=True)
            st.divider()
            st.markdown("#### 🏥 Find Care Nearby")
            st.link_button("🗺️ Hospitals near me", "https://www.google.com/maps/search/hospital+near+me")
            st.link_button("💊 Pharmacies near me", "https://www.google.com/maps/search/pharmacy+near+me")
            st.caption("Tap a number on your phone to call directly.")
    with sos_col:
        sos_key = f"sos_{pid}"
        state = st.session_state.get(sos_key, "idle")
        if state == "idle":
            if st.button("🆘 SOS · Contact Family", use_container_width=True):
                st.session_state[sos_key] = "armed"
                st.rerun()
        elif state == "armed":
            family = db._rows("SELECT name FROM users WHERE role='family' AND patient_id=?", (pid,))
            names = ", ".join(f["name"] for f in family) if family else "No family linked"
            st.warning(f"Alert → **{names}**. Confirm?")
            c1, c2 = st.columns(2)
            if c1.button("✓ Send", type="primary", key=f"{sos_key}_yes", use_container_width=True):
                db.send_message(
                    u["name"], "patient", pid,
                    "🆘 SOS — Urgent help needed",
                    f"{u['name']} has triggered an urgent SOS from the MHL MEDDATA app. "
                    f"Please contact them immediately or call emergency services if needed.",
                )
                st.session_state[sos_key] = "sent"
                st.rerun()
            if c2.button("✗ Cancel", key=f"{sos_key}_no", use_container_width=True):
                st.session_state[sos_key] = "idle"
                st.rerun()
        else:  # sent
            st.success("🆘 Alert sent!")
            if st.button("↺ Reset", key=f"{sos_key}_reset", use_container_width=True):
                st.session_state[sos_key] = "idle"
                st.rerun()

    if not rows:
        return _empty()

    # Next visit banner
    patient = db.get_patient(pid)
    appt_str = patient.get("next_appointment") if patient else None
    lv = db.last_visit(pid)
    if appt_str:
        try:
            import pandas as pd
            appt = pd.to_datetime(appt_str).date()
            today = _date.today()
            days = (appt - today).days
            if days < 0:
                icon, msg, cls = "⚠️", f"Your appointment was <b>{abs(days)} day{'s' if abs(days)!=1 else ''} ago</b> — please reschedule.", "urgent"
            elif days == 0:
                icon, msg, cls = "📅", "Your appointment is <b>today</b>.", "today"
            elif days <= 7:
                icon, msg, cls = "📅", f"Your next visit is in <b>{days} day{'s' if days!=1 else ''}</b> — {appt.strftime('%d %b %Y')}.", "soon"
            else:
                icon, msg, cls = "📅", f"Your next visit is on <b>{appt.strftime('%d %b %Y')}</b> — {days} days away.", ""
            st.markdown(
                f"<div class='appt-banner {cls}'>{icon} {msg}</div>",
                unsafe_allow_html=True,
            )
        except Exception:
            pass

    S.summary_header(pid, rows)

    a, b = st.columns([1, 1.6], gap="large")
    with a:
        ui.section("Health by area")
        st.plotly_chart(charts.category_radar(rows), width="stretch", config=charts.CFG, key="radar")
    with b:
        ui.section(t("ai_summary"))
        # Pipeline: MRN → biomarker data → to_text() → DeepSeek → human language → display
        with st.container(border=True):
            text = S.ai_card(pid, rows, "patient", "pat_ai")
        d1, d2 = st.columns(2)
        d1.download_button("📄 My health report (PDF)", build_pdf(pid, rows, text, "My health report"),
                           file_name=f"{pid}_report.pdf", mime="application/pdf",
                           use_container_width=True)
        d2.download_button("🩺 Clinical summary (for specialist)",
                           build_clinical_pdf(pid, rows),
                           file_name=f"{pid}_clinical.pdf", mime="application/pdf",
                           use_container_width=True,
                           help="Compact one-pager with clinical detail — give this to a doctor outside MHL.")

    S.results_explorer(rows, "pat")


def ask():
    pid = _pid()
    _, rows = S.load(pid)
    st.title("Ask about your results")
    if not rows:
        return _empty()
    S.chat_box(pid, rows, "patient", "pat_chat")


def add_report():
    st.title(t("new_report"))
    S.upload_form(_pid(), "pat_up", "patient")


def notes():
    st.title(t("notes"))
    S.notes_tab(_pid(), "pat_notes")


def medicines():
    pid = _pid()
    _, rows = S.load(pid)
    S.medicines_tab(pid, "pat_med", role="patient")


def inbox():
    patient_inbox()
