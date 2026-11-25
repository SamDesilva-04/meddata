"""Family member view — diaspora son monitoring father's health.

Simplified (default): Next Visit ring + Healthomograph + plain-language AI summary.
Advanced: full biomarker explorer (read-only).
Toggle floats at bottom-right corner.
"""
from __future__ import annotations
from datetime import date as _date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import agents, analytics, charts, db, i18n, ui
from config import BRAND as B, STATE, DISCLAIMER
from i18n import t


# ── Floating toggle CSS ────────────────────────────────────────
_TOGGLE_CSS = """
<style>
/* Float the segmented toggle to bottom-right of the main area only */
[data-testid="stMain"] [data-testid="stSegmentedControl"] {
    position: fixed !important;
    bottom: 2rem !important;
    right: 2rem !important;
    z-index: 1000 !important;
    background: #fff !important;
    border-radius: 999px !important;
    padding: 4px !important;
    box-shadow: 0 4px 24px rgba(11,42,67,0.14) !important;
    border: 1px solid var(--line) !important;
}
/* Ensure page content doesn't hide under the toggle */
[data-testid="stMain"] .block-container {
    padding-bottom: 5rem !important;
}
</style>
"""


# ── Healthomograph ─────────────────────────────────────────────
def _visit_scores(df: pd.DataFrame) -> tuple[list, list]:
    """Cumulative health_score for each unique visit date."""
    dates, scores = [], []
    for d in sorted(df["date"].unique()):
        sub = df[df["date"] <= d].sort_values("date").groupby("biomarker").tail(1)
        rows = analytics.panel_summary(sub)
        dates.append(d)
        scores.append(analytics.health_score(rows))
    return dates, scores


def _healthomograph(df: pd.DataFrame) -> go.Figure:
    dates, scores = _visit_scores(df)
    if not dates:
        return go.Figure()
    point_colors = [
        STATE["normal"]["color"] if s >= 75 else
        STATE["borderline"]["color"] if s >= 50 else
        STATE["abnormal"]["color"]
        for s in scores
    ]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=scores, mode="lines",
        line=dict(color=B["teal"], width=3, shape="spline", smoothing=0.8),
        fill="tozeroy", fillcolor="rgba(14,143,139,0.09)",
        showlegend=False, hoverinfo="skip",
    ))
    fig.add_trace(go.Scatter(
        x=dates, y=scores, mode="markers", showlegend=False,
        marker=dict(size=14, color=point_colors, line=dict(color="#fff", width=3)),
        hovertemplate="%{x|%d %b %Y}<br><b>Health score: %{y}/100</b><extra></extra>",
    ))
    for y_val, label, col in [
        (75, "Good", STATE["normal"]["color"]),
        (50, "Fair", STATE["borderline"]["color"]),
    ]:
        fig.add_hline(y=y_val, line_dash="dot", line_color=col, opacity=0.4,
                      annotation_text=label, annotation_position="top right",
                      annotation_font=dict(size=11, color=col))
    fig.update_layout(
        height=270,
        margin=dict(l=8, r=55, t=16, b=8),
        font=dict(family="Figtree, sans-serif", color=B["ink"], size=13),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        yaxis=dict(range=[0, 108], title="Health score", ticksuffix="/100",
                   gridcolor="#E9F0F2", zeroline=False, tickfont=dict(color=B["ink_soft"])),
        xaxis=dict(tickformat="%b %Y", showgrid=False, linecolor=B["line"],
                   tickfont=dict(color=B["ink_soft"])),
        hoverlabel=dict(bgcolor="#fff", font_size=13, bordercolor=B["line"]),
    )
    return fig


# ── Next-visit countdown ring ──────────────────────────────────
def _ring_svg(pct: float, line1: str, line2: str, col: str, size: int = 190) -> str:
    r = 70
    circ = 2 * 3.14159 * r
    off = circ * (1 - min(max(pct, 0), 1))
    return (
        f"<div style='text-align:center'>"
        f"<svg width='{size}' height='{size}' viewBox='0 0 160 160' role='img'>"
        f"<circle cx='80' cy='80' r='{r}' fill='none' stroke='#E7EEF1' stroke-width='14'/>"
        f"<circle cx='80' cy='80' r='{r}' fill='none' stroke='{col}' stroke-width='14' "
        f"stroke-linecap='round' stroke-dasharray='{circ:.1f}' stroke-dashoffset='{off:.1f}' "
        f"transform='rotate(-90 80 80)'/>"
        f"<text x='80' y='74' text-anchor='middle' font-family='Bricolage Grotesque' "
        f"font-weight='800' font-size='26' fill='{B['ink']}'>{ui.esc(line1)}</text>"
        f"<text x='80' y='96' text-anchor='middle' font-family='Figtree' "
        f"font-size='13' fill='{B['ink_soft']}'>{ui.esc(line2)}</text>"
        f"</svg></div>"
    )


def _next_visit_svg(next_appt: str | None, last_visit, size: int = 190) -> str:
    today = _date.today()
    # Resolve appointment date
    if next_appt:
        try:
            appt = pd.to_datetime(next_appt).date()
        except Exception:
            appt = None
    else:
        appt = None
    if appt is None and last_visit is not None:
        appt = pd.to_datetime(last_visit).date() + pd.Timedelta(days=90)
    if appt is None:
        return _ring_svg(0, "No data", "", "#8A9BA8", size)

    days_left = (appt - today).days
    interval = max((appt - (pd.to_datetime(last_visit).date() if last_visit else appt - pd.Timedelta(days=90))).days, 1)
    pct = 1 - days_left / interval  # fills up as appointment approaches

    if days_left < 0:
        return _ring_svg(1.0, "Overdue", f"{abs(days_left)}d ago", STATE["critical"]["color"], size)
    if days_left == 0:
        return _ring_svg(1.0, "Today!", "", STATE["normal"]["color"], size)
    if days_left <= 3:
        col = STATE["critical"]["color"]
    elif days_left <= 14:
        col = STATE["borderline"]["color"]
    else:
        col = STATE["normal"]["color"]
    return _ring_svg(max(pct, 0.05), f"{days_left} days", "Next visit", col, size)


# ── Family AI summary (plain language) ────────────────────────
def _family_summary(pid: str, rows: list[dict]) -> str:
    lv = db.last_visit(pid)
    ck = f"family::{pid}::{lv}::{i18n.lang()}"
    if ck not in st.session_state:
        with st.spinner("Getting a simple update…"):
            st.session_state[ck] = agents.simplify(rows, i18n.lang())
    return st.session_state[ck]


def _clear_summary(pid: str):
    lv = db.last_visit(pid)
    ck = f"family::{pid}::{lv}::{i18n.lang()}"
    st.session_state.pop(ck, None)


# ── Views ──────────────────────────────────────────────────────
def _simplified(pid: str, df: pd.DataFrame, rows: list[dict], patient: dict):
    score = analytics.health_score(rows)
    lv = db.last_visit(pid)
    _score_tip = (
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

    # Father's name from their user account
    father_rows = db._rows("SELECT name FROM users WHERE patient_id=? AND role='patient'", (pid,))
    father_name = father_rows[0]["name"] if father_rows else pid
    first = father_name.split()[0] if father_name else pid

    # Hero
    lv_str = lv.strftime("%d %b %Y") if lv else "No visits yet"
    location = patient.get("location") or ""
    loc_html = f"&nbsp;·&nbsp; 📍 {ui.esc(location)}" if location else ""
    st.markdown(f"""
    <div class='hero' style='margin-bottom:1.5rem'>
        <div style='font-size:.8rem;opacity:.7;letter-spacing:.1em;text-transform:uppercase'>
            Family Health Monitor
        </div>
        <h1>How is {ui.esc(first)} doing?</h1>
        <p>Last checked: {lv_str} &nbsp;·&nbsp; Health score <b>{score}/100</b><span class='tip-wrap'><span class='info-sup' style='background:rgba(255,255,255,.45);color:#0B2A43'>?</span><span class='tip-box-down' style='color:#e8f0f5'>{_score_tip}</span></span>{loc_html}</p>
    </div>
    """, unsafe_allow_html=True)

    # Next Visit + Healthomograph
    c1, c2 = st.columns([1, 2.1])
    with c1:
        st.markdown(f"<div class='sec'>{t('next_visit')}</div>", unsafe_allow_html=True)
        st.markdown(
            _next_visit_svg(patient.get("next_appointment"), lv, size=190),
            unsafe_allow_html=True,
        )
        if patient.get("next_appointment"):
            try:
                appt = pd.to_datetime(patient["next_appointment"])
                st.markdown(f"<div class='muted' style='text-align:center;margin-top:.4rem'>"
                            f"{appt.strftime('%d %b %Y')}</div>", unsafe_allow_html=True)
            except Exception:
                pass

    with c2:
        _lhi_tip = (
            "This chart shows how your father's overall health has changed across every lab visit. "
            "Each dot is one visit — green means a good score (75 or above), "
            "orange means fair (50–74), and red means attention is needed (below 50). "
            "The line rising over time means health is improving; a falling line means it needs focus."
        )
        st.markdown(
            f"<div class='sec'>{t('healthomograph')}"
            f"<span class='tip-wrap'><span class='info-sup'>?</span>"
            f"<span class='tip-box'>{ui.esc(_lhi_tip)}</span></span></div>",
            unsafe_allow_html=True,
        )
        if not df.empty:
            st.plotly_chart(_healthomograph(df), width="stretch", config=charts.CFG)
        else:
            st.markdown("<div class='card tint muted'>No visit data yet.</div>", unsafe_allow_html=True)

    # Plain-language AI summary
    st.markdown("<div class='sec'>Health Update</div>", unsafe_allow_html=True)
    if rows:
        _, col_ref = st.columns([9, 1])
        if col_ref.button("↺", key="fam_refresh", help="Refresh summary"):
            _clear_summary(pid)
        summary = _family_summary(pid, rows)
        st.markdown(
            f"<div class='card' style='font-size:1.05rem;line-height:1.7'>{ui.esc(summary)}</div>",
            unsafe_allow_html=True,
        )
        st.caption(f"_{DISCLAIMER}_")
    else:
        st.markdown("<div class='card tint muted'>No results on file yet.</div>", unsafe_allow_html=True)


def _advanced(pid: str, df: pd.DataFrame, rows: list[dict]):
    """Full clinical-style view, read-only."""
    from views import shared
    if rows:
        shared.summary_header(pid, rows)
        st.divider()
        shared.results_explorer(rows, f"fam_adv_{pid}")
        with st.expander("AI detailed summary"):
            shared.ai_card(pid, rows, "patient", f"fam_ai_{pid}")
    else:
        st.info(t("no_data"))


# ── Entry point ────────────────────────────────────────────────
def family_home():
    u = st.session_state["user"]
    pid = u.get("patient_id", "")
    if not pid:
        st.error("No patient linked to your family account. Contact your admin.")
        return

    # Lazy import to avoid circular
    from views.shared import load
    df, rows = load(pid)
    patient = db.get_patient(pid)

    # Inject floating toggle CSS
    st.markdown(_TOGGLE_CSS, unsafe_allow_html=True)

    advanced = st.session_state.get("family_advanced", False)

    if advanced:
        _advanced(pid, df, rows)
    else:
        _simplified(pid, df, rows, patient)

    # Floating bottom-right toggle (CSS positions this element)
    current = t("simplified") if not advanced else t("advanced")
    sel = st.segmented_control(
        "View mode",
        options=[t("simplified"), t("advanced")],
        default=current,
        key="fam_view_seg",
        label_visibility="collapsed",
    )
    if sel is not None and sel != current:
        st.session_state["family_advanced"] = not advanced
        st.rerun()
