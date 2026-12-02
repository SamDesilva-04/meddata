"""Clinician views: cohort, patient 360, add report, messaging."""
import pandas as pd
import streamlit as st
import agents, analytics, charts, db, i18n, ui
from i18n import t
from report import build_pdf
from views import shared as S
from views.messages import clinician_messaging
from config import RISK


@st.cache_data(ttl=30, show_spinner=False)
def _cohort():
    df = db.all_history()
    out = []
    for pid, g in df.groupby("patient_id"):
        rows = analytics.panel_summary(g)
        key = next((r for r in rows if r["biomarker"] == "HbA1c"), rows[0] if rows else None)
        if not key:
            continue
        out.append({
            "Patient": pid,
            "Group": db.get_patient(pid).get("glucose_status") or analytics.glycaemic_band(rows).split()[0],
            "Score": analytics.health_score(rows),
            "Risk": analytics.overall_risk(rows),
            "Alerts": len(analytics.alerts(rows)),
            "Marker": key["biomarker"],
            "Latest": key["latest"],
            "Trend": key["values"],
        })
    return df, pd.DataFrame(out)


def cohort():
    st.title("Cohort overview")
    df, c = _cohort()
    if c.empty:
        return st.info("No data yet. Add a patient report or use the demo data.")
    k = st.columns(4)
    k[0].markdown(ui.kpi("Patients", len(c), f"{len(df)} readings"), unsafe_allow_html=True)
    k[1].markdown(ui.kpi("High risk", int((c.Risk == "HIGH").sum()), "need review first", RISK["HIGH"]), unsafe_allow_html=True)
    k[2].markdown(ui.kpi("Active alerts", int(c.Alerts.sum()), "across the cohort", "#B3203A" if c.Alerts.sum() else None), unsafe_allow_html=True)
    k[3].markdown(ui.kpi("Average score", f"{c.Score.mean():.0f}", "out of 100"), unsafe_allow_html=True)

    a, b = st.columns([1, 2.2], gap="large")
    with a:
        ui.section("Risk mix")
        st.plotly_chart(charts.risk_donut(c.Risk.value_counts().to_dict()), width="stretch",
                        config=charts.CFG, key="donut")
    with b:
        ui.section("Who is out of range, and on what")
        st.markdown(" ".join(ui.pill(k) for k in ("normal", "borderline", "abnormal", "critical")) +
                    "<span class='muted'> &nbsp;latest value per marker</span>", unsafe_allow_html=True)
        st.plotly_chart(charts.cohort_heatmap(analytics.cohort_matrix(df)), width="stretch",
                        config=charts.CFG, key="heat")

    ui.section("Priority list")
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    c = c.assign(_o=c.Risk.map(order)).sort_values(["_o", "Score"]).drop(columns="_o").reset_index(drop=True)
    ev = st.dataframe(c, hide_index=True, width="stretch", on_select="rerun",
                      selection_mode="single-row",
                      column_config={
                          "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%d"),
                          "Trend": st.column_config.LineChartColumn("Key marker trend"),
                          "Marker": None,
                      })
    sel = ev.selection.rows
    if sel and st.button(f"Open {c.loc[sel[0], 'Patient']} in Patient 360", type="primary"):
        st.session_state["p360"] = c.loc[sel[0], "Patient"]
        st.rerun()


def patient360():
    st.title(t("patient360"))
    ps = [p["patient_id"] for p in db.list_patients()]
    if not ps:
        return st.info("No patients yet.")
    pid = st.selectbox("Patient (MRN)", ps,
                       index=ps.index(st.session_state.get("p360")) if st.session_state.get("p360") in ps else 0,
                       key="p360")
    p = db.get_patient(pid)
    df, rows = S.load(pid)
    bits = [x for x in (p.get("glucose_status"), f"{p.get('age')} y" if p.get("age") else "", p.get("sex")) if x]
    st.markdown(f"<div class='muted'>{ui.esc(' · '.join(bits))}</div>", unsafe_allow_html=True)
    if not rows:
        return st.info("No results for this patient yet.")

    S.summary_header(pid, rows)

    t1, t2, t3, t4, t5 = st.tabs(["Overview", "Trends", t("decisions"), t("medicines"), t("notes")])
    with t1:
        a, b = st.columns([1, 1.7], gap="large")
        with a:
            ui.section("Health by area")
            st.plotly_chart(charts.category_radar(rows), width="stretch", config=charts.CFG, key="c_radar")
        with b:
            ui.section("AI clinical analysis (DeepSeek)")
            spec = st.segmented_control("Lens", list(agents.SPECIALISTS), default="Comprehensive", key="spec") or "Comprehensive"
            with st.container(border=True):
                text = S.ai_card(pid, rows, "clinician", "cl_ai", spec)
            st.download_button("Export PDF report",
                               build_pdf(pid, rows, text, "Clinical insights report"),
                               file_name=f"{pid}_clinical.pdf", mime="application/pdf")
    with t2:
        S.results_explorer(rows, "cl")
    with t3:
        crit = [r for r in rows if r["state"] == "critical"]
        hi = [r for r in rows if r["risk"] == "HIGH" and r["state"] != "critical"]
        med = [r for r in rows if r["risk"] == "MEDIUM"]
        fmt = lambda r: f"**{r['biomarker']}** {r['latest']:g} {r['unit']} · {r['trend']} {r['change_pct']:+.0f}% over {r['n']} readings"
        if crit: st.error("Immediate attention\n\n" + "\n".join("- " + fmt(r) for r in crit))
        if hi: st.warning("High risk — consider further investigation\n\n" + "\n".join("- " + fmt(r) for r in hi))
        if med: st.info("Borderline — monitor closely\n\n" + "\n".join("- " + fmt(r) for r in med[:6]))
        if not (crit or hi or med): st.success("All markers are within acceptable ranges.")
        ui.section("Follow-up checklist")
        for label, sugg in analytics.followups(rows):
            st.checkbox(label, value=sugg, key=f"chk_{pid}_{label}")
    with t4:
        S.medicines_tab(pid, "cl_med", role="clinician")
    with t5:
        S.notes_tab(pid, "cl_notes")


def add_report():
    st.title(t("new_report"))
    existing = [p["patient_id"] for p in db.list_patients()]
    c1, c2 = st.columns(2)
    pick = c1.selectbox("Existing patient", ["— new patient —"] + existing)
    new = c2.text_input("New patient MRN", disabled=pick != "— new patient —")
    pid = new.strip() if pick == "— new patient —" else pick
    if pid:
        S.upload_form(pid, "cl_up", "clinician")
    else:
        st.caption("Choose a patient or enter a new MRN to continue.")


def pending_reviews():
    """Review queue: external uploads + upcoming appointments."""
    import notifier
    st.title("Pending reviews")

    ui.section("📎 External reports to review")
    try:
        ext = db.external_uploads(100)
    except Exception:
        ext = []
    if not ext:
        st.info("No external reports uploaded by patients yet.")
    else:
        st.markdown(f"<div class='muted'>{len(ext)} external upload batch(es) from patients. "
                    f"These are not MHL-issued reports — review and reconcile.</div>",
                    unsafe_allow_html=True)
        for e in ext[:30]:
            patient = db.get_patient(e["patient_id"])
            users = db._rows("SELECT name FROM users WHERE patient_id=? AND role='patient'",
                             (e["patient_id"],))
            name = users[0]["name"] if users else e["patient_id"]
            c1, c2 = st.columns([5, 1])
            c1.markdown(
                f"<div class='card tint' style='border-left:3px solid #D99A0B;margin:.4rem 0'>"
                f"<b>{ui.esc(name)}</b> · MRN {e['patient_id']} · "
                f"collection {e['date']} · {e['n']} marker(s)<br>"
                f"<span class='muted' style='font-size:12.5px'>"
                f"📊 {ui.esc(e.get('biomarkers', ''))}</span>"
                f"</div>", unsafe_allow_html=True)
            if c2.button("Open in 360", key=f"ext_{e['patient_id']}_{e['date']}",
                         use_container_width=True):
                st.session_state["p360"] = e["patient_id"]
                st.switch_page("Patient 360") if False else st.rerun()

    st.divider()
    ui.section("📅 Upcoming appointments (next 7 days)")
    appts = notifier.upcoming_appointments(7)
    if not appts:
        st.info("No appointments in the next 7 days.")
    else:
        for p in appts:
            when = "today" if p["days_away"] == 0 else "tomorrow" if p["days_away"] == 1 else f"in {p['days_away']} days"
            col_badge = "#E4572E" if p["days_away"] <= 1 else "#D99A0B" if p["days_away"] <= 3 else "#0E8F8B"
            c1, c2 = st.columns([5, 1])
            c1.markdown(
                f"<div class='card tint' style='border-left:3px solid {col_badge};margin:.3rem 0'>"
                f"<b>{ui.esc(p.get('name', p['patient_id']))}</b> · MRN {p['patient_id']}<br>"
                f"<span class='muted'>📅 {p['next_appointment']} ({when})"
                f"{' · 📧 ' + p['email'] if p.get('email') else ''}</span>"
                f"</div>", unsafe_allow_html=True)
            if c2.button("Open", key=f"appt_{p['patient_id']}", use_container_width=True):
                st.session_state["p360"] = p["patient_id"]
                st.rerun()


def messaging():
    clinician_messaging()
