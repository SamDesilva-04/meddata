"""Components reused across role pages."""
from __future__ import annotations
import pandas as pd
import streamlit as st
import agents, analytics, catalog, charts, db, i18n, ingest, ui
from i18n import t
from config import RISK

def user() -> dict:
    return st.session_state["user"]

def load(pid: str) -> tuple[pd.DataFrame, list[dict]]:
    df = db.history(pid)
    return df, analytics.panel_summary(df) if not df.empty else []

def summary_header(pid: str, rows: list[dict]):
    score, risk = analytics.health_score(rows), analytics.overall_risk(rows)
    n_ok = sum(r["state"] == "normal" for r in rows)
    n_bad = sum(r["state"] in ("abnormal", "critical") for r in rows)
    n_imp = sum(bool(r["improving"]) for r in rows)
    lv = db.last_visit(pid)
    c0, c1, c2, c3, c4 = st.columns([1.3, 1, 1, 1, 1])
    _score_tip_html = (
        "<b style='font-size:12.5px;letter-spacing:.02em;opacity:.7'>HOW THIS SCORE WORKS</b><br><br>"
        "Each test result is rated against its healthy range:<br><br>"
        "<b>✅ Healthy</b> &nbsp;= 100 pts<br>"
        "<b>🟡 Borderline</b> &nbsp;= 70 pts<br>"
        "<b>🟠 Outside range</b> = 35 pts<br>"
        "<b>🔴 Critical</b> &nbsp;= 0 pts<br><br>"
        "Improving results <b>add</b> a few points.<br>"
        "Worsening results <b>deduct</b> a few points.<br><br>"
        "<span style='opacity:.7;font-size:11px'>Final score = average across all tests on file.</span>"
    )
    with c0:
        st.markdown(
            f"<div class='sec' style='margin-bottom:.4rem'>{ui.esc(t('score'))}"
            f"<span class='tip-wrap'><span class='info-sup'>?</span>"
            f"<span class='tip-box-down'>{_score_tip_html}</span>"
            f"</span></div>"
            f"<div class='card' style='padding:.6rem'>{ui.score_ring(score)}</div>",
            unsafe_allow_html=True,
        )
    c1.markdown(ui.kpi(t("risk"), risk.title(), analytics.glycaemic_band(rows), RISK[risk],
        tip="LOW: all markers in or near range. MEDIUM: some abnormal values or worsening trends. HIGH: critical values or multiple markers deteriorating simultaneously."),
        unsafe_allow_html=True)
    c2.markdown(ui.kpi(t("in_range"), f"{n_ok}/{len(rows)}", "markers", "#1E9E6A",
        tip="Count of biomarkers whose latest measured value falls within the standard clinical reference range for this test."),
        unsafe_allow_html=True)
    c3.markdown(ui.kpi(t("attention"), n_bad, "abnormal or critical", "#E4572E" if n_bad else None,
        tip="Biomarkers classified as Abnormal (outside reference range) or Critical (far outside range and clinically significant)."),
        unsafe_allow_html=True)
    c4.markdown(ui.kpi(t("improving"), n_imp, f"{t('last_visit')}: {lv:%d %b %Y}" if lv else "",
        tip="Biomarkers whose latest value is closer to the reference range than the first recorded value — a positive trend."),
        unsafe_allow_html=True)
    n_visits = len(set(r["date"] for r in rows))
    st.markdown(
        f"<div style='font-size:11px;color:#8A9BA8;text-align:right;margin-top:-.5rem'>"
        f"✓ Reference-validated &nbsp;·&nbsp; {len(rows)} biomarkers &nbsp;·&nbsp; {n_visits} visit{'s' if n_visits != 1 else ''}"
        f"</div>",
        unsafe_allow_html=True,
    )
    lang = i18n.lang()
    raw_alerts = analytics.alerts(rows)[:4]
    alerts_t = agents.translate_many(raw_alerts, lang) if lang != "en" else raw_alerts
    for a in alerts_t:
        st.markdown(f"<div class='alertbox'>✖ {ui.esc(a)}</div>", unsafe_allow_html=True)
    hints = analytics.correlation_hints(rows)
    if hints and lang != "en":
        all_strs = [h["pattern"] for h in hints] + [h["description"] for h in hints]
        trans = agents.translate_many(all_strs, lang)
        n = len(hints)
        for i, h in enumerate(hints):
            h["pattern"] = trans[i]
            h["description"] = trans[n + i]
    for h in hints:
        st.markdown(
            f"<div class='corr-hint'>"
            f"🔗 <b>{ui.esc(h['pattern'])}</b><br>"
            f"<span class='corr-desc'>{ui.esc(h['description'])}</span></div>",
            unsafe_allow_html=True,
        )

def results_explorer(rows: list[dict], key: str):
    ui.section("Trend explorer")
    names = [r["biomarker"] for r in rows]
    default = names.index("HbA1c") if "HbA1c" in names else 0
    sel = st.selectbox("Biomarker", names, index=default, key=f"{key}_sel", label_visibility="collapsed")
    row = next(r for r in rows if r["biomarker"] == sel)
    l, r_ = st.columns([2.2, 1])
    with l:
        st.plotly_chart(charts.trend(row), width="stretch", config=charts.CFG, key=f"{key}_trend")
    with r_:
        st.markdown(ui.range_strip(row["biomarker"], row["latest"], row["unit"], row["ref_low"], row["ref_high"],
                                   row["state"], extra=f"· {row['trend']} {row['change_pct']:+.0f}%"), unsafe_allow_html=True)
        st.markdown(f"<div class='card tint muted'>{ui.esc(row['description'] or 'No description available.')}</div>", unsafe_allow_html=True)
    ui.section("All results")
    cats = sorted({r["category"] for r in rows}, key=lambda c: catalog.CATEGORY_LABEL.get(c, c))
    tabs = st.tabs(["All"] + [catalog.CATEGORY_LABEL.get(c, c.title()) for c in cats])
    for tb, c in zip(tabs, [None] + cats):
        with tb:
            sub = [r for r in rows if c is None or r["category"] == c]
            cols = st.columns(2)
            for i, r in enumerate(sub):
                sp = charts.spark(r["values"], ui.STATE[r["state"]]["color"])
                cols[i % 2].markdown(ui.range_strip(r["biomarker"], r["latest"], r["unit"], r["ref_low"], r["ref_high"],
                                                    r["state"], extra=f"{sp}"), unsafe_allow_html=True)

def ai_card(pid: str, rows: list[dict], audience: str, key: str, specialist="Comprehensive"):
    """
    Core pipeline:
    MRN → db.history() → panel_summary() → to_text() [text embedding]
    → DeepSeek API → human language summary → dashboard display.
    """
    lv = db.last_visit(pid)
    ck = f"ai::{pid}::{lv}::{i18n.lang()}::{audience}::{specialist}"
    if st.button("Refresh AI summary", key=f"{key}_ref"):
        st.session_state.pop(ck, None)
    if ck not in st.session_state:
        with st.spinner("Analysing your results…"):
            st.session_state[ck] = agents.analyse(rows, audience, specialist, i18n.lang())
    st.markdown(st.session_state[ck])
    return st.session_state[ck]

def chat_box(pid: str, rows: list[dict], audience: str, key: str):
    ck = f"{user()['email']}::{pid}"
    hist = db.get_messages(ck)
    for m in hist:
        with st.chat_message(m["role"], avatar="🧪" if m["role"] == "assistant" else "🙂"):
            st.markdown(m["content"])
    if not hist:
        st.caption("Ask in your own words. Answers use only your saved results.")
    prompt = None
    cols = st.columns(3)
    for i, q in enumerate(agents.suggestions(rows)[:3]):
        if cols[i].button(q, key=f"{key}_s{i}", use_container_width=True):
            prompt = q
    prompt = st.chat_input(t("ask"), key=f"{key}_in") or prompt
    if prompt:
        db.add_message(ck, "user", prompt)
        with st.spinner("Thinking…"):
            ans = agents.chat(prompt, rows, hist, audience, i18n.lang())
        db.add_message(ck, "assistant", ans); st.rerun()
    if hist and st.button("Clear conversation", key=f"{key}_clr"):
        db.clear_messages(ck); st.rerun()

def upload_form(pid: str, key: str, audience: str):
    import s3_logger
    f = st.file_uploader(t("upload"), type=["pdf", "txt"], key=f"{key}_f")
    if not f:
        st.caption("Tip: the parser skips addresses, phone numbers and PIN codes.")
        return
    file_bytes = f.getvalue()
    rows, d, text = ingest.from_pdf(file_bytes, f.name)
    is_mhl = ingest.is_mhl_report(text)
    if is_mhl:
        st.markdown("<div class='card tint' style='border-left:3px solid #0E8F8B'>"
                    "✓ Detected as an MHL lab report.</div>", unsafe_allow_html=True)
    else:
        st.markdown("<div class='card tint' style='border-left:3px solid #D99A0B'>"
                    "ℹ️ This report was not issued by MHL. It will be stored as an "
                    "<b>external report</b> and flagged for your clinician to review."
                    "</div>", unsafe_allow_html=True)
    if not rows:
        st.warning("No known biomarkers found. Try a text-based PDF or use manual entry below.")
    date = st.date_input("Collection date", value=(d or pd.Timestamp.today()).date(), key=f"{key}_d")
    ed = st.data_editor(pd.DataFrame(rows or [{"biomarker": "", "value": 0.0, "unit": ""}]),
                        num_rows="dynamic", width="stretch", key=f"{key}_ed",
                        column_config={"biomarker": st.column_config.TextColumn("Biomarker"),
                                       "value": st.column_config.NumberColumn("Value", format="%g")})
    if st.button(t("analyse"), type="primary", key=f"{key}_go"):
        clean = [r for r in ed.to_dict("records") if r.get("biomarker") and r.get("value") not in (None, "")]
        source = "mhl_report" if is_mhl else "external"
        n = db.save_readings(pid, [{**r, "date": date} for r in clean], source)
        s3_key = s3_logger.upload_file(pid, f.name, file_bytes,
                                       content_type=f.type or "application/pdf")
        db.log_audit(user()["email"], "upload_report", patient_id=pid,
                     detail=f"source={source} readings={n} s3_key={s3_key or 'none'}")
        if not is_mhl:
            st.success(f"Saved {n} results as an external report for {pid} on {date:%d %b %Y}. "
                       f"Your clinician will see this flagged in their dashboard.")
        else:
            st.success(f"Saved {n} results for {pid} on {date:%d %b %Y}.")
        st.rerun()

def notes_tab(pid: str, key: str):
    ui.section(t("notes"))
    with st.form(f"{key}_nf", clear_on_submit=True):
        txt = st.text_area("What was discussed? Decisions, medication changes, questions for next time.", height=110)
        if st.form_submit_button(t("save_note"), type="primary") and txt.strip():
            db.add_note(pid, user()["name"], txt); st.rerun()
    for n in db.list_notes(pid):
        ts = n["created"].strftime("%d %b %Y, %H:%M") if hasattr(n["created"], "strftime") else str(n["created"])[:16]
        st.markdown(f"<div class='note'><div class='muted'>{ts} · {ui.esc(n['author'])}</div>{ui.esc(n['text'])}</div>", unsafe_allow_html=True)

def medicines_tab(pid: str, key: str, role: str = "patient"):
    ui.section(t("medicines"))
    prescriptions = db.get_prescriptions(pid)
    active = [p for p in prescriptions if p["active"]]
    inactive = [p for p in prescriptions if not p["active"]]
    if active:
        for p in active:
            c1, c2 = st.columns([5, 1])
            c1.markdown(f"**{ui.esc(p['name'])}** {ui.esc(p['dose'])} · {ui.esc(p['frequency'])}<br>"
                        f"<span class='muted'>{ui.esc(p['instructions'])}</span>", unsafe_allow_html=True)
            if role == "clinician" and c2.button("Stop", key=f"{key}_stop_{p['id']}"):
                db.set_prescription_active(p["id"], False); st.rerun()
    else:
        st.markdown("<div class='card tint muted'>No active medicines.</div>", unsafe_allow_html=True)
    if role == "clinician":
        with st.expander("Add prescription"):
            with st.form(f"{key}_rx", clear_on_submit=True):
                n = st.text_input("Medicine name"); dose = st.text_input("Dose", placeholder="e.g. 500mg")
                freq = st.text_input("Frequency", placeholder="e.g. Twice daily")
                dur = st.text_input("Duration", placeholder="e.g. 3 months")
                instr = st.text_area("Instructions", height=60)
                if st.form_submit_button("Add", type="primary"):
                    if n:
                        db.add_prescription(pid, n, dose, freq, dur, instr, prescriber=user()["name"])
                        st.success(f"Prescription added for {pid}."); st.rerun()
    if inactive:
        with st.expander(f"Past medicines ({len(inactive)})"):
            for p in inactive:
                st.markdown(f"~~{ui.esc(p['name'])}~~ {ui.esc(p['dose'])} · {ui.esc(p['frequency'])}", unsafe_allow_html=True)
