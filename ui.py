"""Theme, brand mark and reusable HTML components (MHL MEDDATA)."""
from __future__ import annotations
import base64, html
from pathlib import Path
import streamlit as st
from config import BRAND as B, STATE

_LOGO_PNG = Path(__file__).resolve().parent / "assets" / "logo.png"

def mark_svg(size=34, light=False) -> str:
    c1, c2 = (B["aqua"], "#fff") if light else (B["teal"], B["ink"])
    return (f"<svg width='{size}' height='{size}' viewBox='0 0 40 40' fill='none'>"
            f"<path d='M20 3C20 3 7 17 7 26a13 13 0 0 0 26 0C33 17 20 3 20 3Z' fill='{c1}'/>"
            f"<circle cx='20' cy='26' r='7' fill='none' stroke='{c2}' stroke-width='2.4'/>"
            f"<circle cx='20' cy='26' r='2.2' fill='{c2}'/></svg>")

def mark_uri() -> str:
    return 'data:image/svg+xml;base64,' + base64.b64encode(
        mark_svg(40).replace('<svg ', "<svg xmlns='http://www.w3.org/2000/svg' ").encode()).decode()

def logo(light=False, size=34) -> str:
    img = mark_svg(size, light)
    try:
        if _LOGO_PNG.exists():
            img = f"<img src='data:image/png;base64,{base64.b64encode(_LOGO_PNG.read_bytes()).decode()}' height='{size}'/>"
    except Exception:
        pass
    ink = "#fff" if light else B["ink"]
    return (f"<span class='brand'>{img}<span class='brand-t' style='color:{ink}'>"
            f"<b>Micro Health</b><i>Laboratories</i></span></span>")

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Figtree:wght@400;500;600;700&display=swap');
:root{{--ink:{B['ink']};--ink2:{B['ink_soft']};--teal:{B['teal']};--teal-d:{B['teal_dark']};--aqua:{B['aqua']};
--mist:{B['mist']};--paper:{B['paper']};--line:{B['line']};}}
html,body,[class*="st-"],.stApp{{font-family:'Figtree',system-ui,sans-serif;color:var(--ink) !important;}}
[data-testid="stIconMaterial"],.material-symbols-rounded,[class*="material-symbols"]{{font-family:'Material Symbols Rounded'!important;}}
.stApp{{background:var(--paper) !important;color:var(--ink) !important;}}
h1,h2,h3,.disp{{font-family:'Bricolage Grotesque','Figtree',sans-serif!important;letter-spacing:-.02em;color:var(--ink);}}
[data-testid="stHeader"]{{background:rgba(246,249,250,.95) !important;backdrop-filter:blur(8px);border-bottom:1px solid var(--line);}}
#MainMenu,footer,[data-testid="stAppDeployButton"]{{visibility:hidden;}}
.block-container{{padding-top:4.2rem;max-width:1240px;}}
[data-testid="stSidebar"]{{background:#fff !important;border-right:1px solid var(--line);}}
/* Force light inputs — overrides dark-mode detection */
input, textarea, [data-baseweb="input"] input, [data-baseweb="textarea"] textarea,
[data-baseweb="base-input"] input {{
  background:#fff !important; color:var(--ink) !important;
  border-color:var(--line) !important; border-radius:10px !important;}}
[data-baseweb="input"], [data-baseweb="base-input"] {{background:#fff !important;border-color:var(--line) !important;border-radius:10px !important;}}
[data-baseweb="select"] > div {{background:#fff !important;color:var(--ink) !important;border-color:var(--line) !important;border-radius:10px !important;}}
div[data-baseweb="popover"] ul {{background:#fff !important;}}
div[data-baseweb="popover"] li {{color:var(--ink) !important;}}
/* Labels */
label,[data-testid="stWidgetLabel"] *,.stMarkdown p,.stMarkdown li {{color:var(--ink) !important;}}
.brand{{display:inline-flex;align-items:center;gap:.6rem;}}
.brand-t{{display:flex;flex-direction:column;line-height:1.02;font-family:'Bricolage Grotesque',sans-serif;}}
.brand-t b{{font-size:1.05rem;font-weight:800;}} .brand-t i{{font-style:normal;font-size:.78rem;font-weight:500;opacity:.8;}}
/* Buttons — always styled, never system-dark */
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button{{
  background:#fff !important;color:var(--ink) !important;
  border-radius:999px !important;font-weight:600 !important;
  border:1.5px solid var(--line) !important;padding:.45rem 1.2rem;transition:all .15s;}}
.stButton>button[kind="primary"],[data-testid="stFormSubmitButton"]>button{{
  background:var(--teal) !important;border-color:var(--teal) !important;color:#fff !important;}}
.stButton>button:hover{{border-color:var(--teal) !important;color:#fff !important;background:var(--teal-d) !important;}}
.stTabs [data-baseweb="tab-list"]{{gap:.25rem;border-bottom:1px solid var(--line);background:transparent !important;}}
.stTabs [data-baseweb="tab"]{{font-weight:600;padding:.6rem 1rem;color:var(--ink2) !important;background:transparent !important;}}
.stTabs [aria-selected="true"]{{color:var(--teal-d) !important;}}
.stTabs [data-baseweb="tab-highlight"]{{background:var(--teal);}}
.card{{background:#fff;border:1px solid var(--line);border-radius:16px;padding:1.1rem 1.25rem;}}
.card.tint{{background:var(--mist);border-color:transparent;}}
.kpi{{background:#fff;border:1px solid var(--line);border-radius:16px;padding:1rem 1.2rem;height:100%;}}
.kpi .v{{font-family:'Bricolage Grotesque',sans-serif;font-size:1.7rem;font-weight:800;line-height:1.15;white-space:nowrap;}}
.kpi .l{{font-size:.85rem;color:var(--ink2);}} .kpi .s{{font-size:.8rem;color:var(--ink2);margin-top:.2rem;}}
.pill{{display:inline-flex;align-items:center;gap:.3rem;font-size:.75rem;font-weight:700;padding:.12rem .55rem;border-radius:999px;}}
.sec{{font-family:'Bricolage Grotesque',sans-serif;font-weight:700;font-size:1.25rem;margin:1.6rem 0 .6rem;}}
.muted{{color:var(--ink2);font-size:.9rem;}}
.rs{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:.8rem 1rem;margin-bottom:.6rem;}}
.rs-top{{display:flex;justify-content:space-between;align-items:center;gap:.5rem;}}
.rs-top b{{font-weight:700;}} .rs-foot{{display:flex;justify-content:space-between;font-size:.78rem;color:var(--ink2);margin-top:.35rem;}}
.rs-track{{position:relative;height:10px;border-radius:99px;background:#E7EEF1;margin-top:.6rem;}}
.rs-band{{position:absolute;top:0;bottom:0;border-radius:99px;background:{STATE['normal']['color']}33;border:1px solid {STATE['normal']['color']}66;}}
.rs-dot{{position:absolute;top:50%;width:16px;height:16px;border-radius:50%;border:3px solid #fff;box-shadow:0 0 0 1.5px var(--c);background:var(--c);transform:translate(-50%,-50%);transition:left .9s cubic-bezier(.2,.8,.2,1);}}
.alertbox{{border-left:4px solid {STATE['critical']['color']};background:#FDF1F3;border-radius:10px;padding:.7rem 1rem;margin:.3rem 0;font-size:.92rem;}}
.note{{border-left:3px solid var(--teal);background:#fff;border-radius:10px;padding:.7rem 1rem;margin:.5rem 0;border:1px solid var(--line);border-left:3px solid var(--teal);}}
.msg-card{{background:#fff;border:1px solid var(--line);border-radius:14px;padding:1rem 1.2rem;margin:.5rem 0;}}
.msg-card.unread{{border-left:4px solid var(--teal);background:var(--mist);}}
.msg-meta{{font-size:.8rem;color:var(--ink2);margin-bottom:.3rem;}}
.hero{{background:radial-gradient(1200px 500px at 85% -10%,#12637a 0%,transparent 60%),linear-gradient(135deg,{B['ink']},#08324d);
border-radius:28px;padding:2.6rem 2.8rem;color:#fff !important;overflow:visible;position:relative;}}
.hero *{{color:#fff !important;}}
.hero h1{{color:#fff !important;font-size:clamp(1.8rem,3.5vw,3rem);line-height:1.1;margin:1rem 0 .7rem;font-weight:800;}}
.hero p{{color:#cfe3ea;font-size:1.05rem;max-width:34rem;}}
.hero p{{color:#cfe3ea !important;font-size:1.05rem;max-width:34rem;}}
.hero .rs{{background:rgba(255,255,255,.07) !important;border-color:rgba(255,255,255,.16) !important;backdrop-filter:blur(6px);}}
.hero .rs-top b,.hero .rs-foot span,.hero .rs-top *{{color:#fff !important;}}
.hero .rs-track{{background:rgba(255,255,255,.14) !important;}}
.feat{{display:flex;gap:.7rem;align-items:flex-start;margin:.55rem 0;}}
.feat span{{color:#e6f2f5 !important;}}
.feat span.i{{background:rgba(143,224,214,.18);color:{B['aqua']} !important;border-radius:8px;padding:.15rem .5rem;font-weight:700;}}
@keyframes slide{{from{{left:3%}}}}
.hero .rs-dot{{animation:slide 1.4s cubic-bezier(.2,.8,.2,1) both;}}
/* ── MHL footer ─────────────────────────────────────── */
.mhl-footer{{
    text-align:center;margin:3.5rem 0 1.2rem;padding-top:1.6rem;
    border-top:1px solid {B['line']};
}}
.mhl-footer-name{{font-weight:700;font-size:15px;color:{B['ink']};letter-spacing:.01em;}}
.mhl-footer-tagline{{font-size:12.5px;color:{B['ink_soft']};font-style:italic;margin:.25rem 0 .75rem;}}
.mhl-footer-accred{{display:flex;justify-content:center;gap:.5rem;flex-wrap:wrap;margin:.6rem 0;}}
.accred-badge{{
    display:inline-block;font-size:9.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;
    padding:3px 10px;border-radius:999px;border:1.5px solid {B['teal']};
    color:{B['teal']};background:rgba(14,143,139,.06);
}}
.accred-badge-light{{
    display:inline-block;font-size:9.5px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;
    padding:3px 10px;border-radius:999px;border:1.5px solid rgba(255,255,255,.55);
    color:rgba(255,255,255,.85);background:rgba(255,255,255,.1);margin-right:4px;
}}
.mhl-footer-contact{{font-size:12px;color:{B['ink_soft']};margin:.65rem 0;line-height:2;}}
.mhl-footer-contact a{{color:{B['teal']};text-decoration:none;}}
.mhl-footer-contact a:hover{{text-decoration:underline;}}
.mhl-footer-legal{{font-size:11px;color:#B0BEC5;margin-top:.8rem;line-height:1.65;}}
.mhl-footer-version{{
    display:inline-block;margin-top:.45rem;padding:2px 9px;border-radius:999px;
    font-size:9.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;
    background:{B['mist']};color:{B['ink_soft']};border:1px solid {B['line']};
}}
/* ── Info tooltip (? superscript) ───────────────────── */
.info-sup{{
    display:inline-flex;align-items:center;justify-content:center;
    width:14px;height:14px;border-radius:50%;
    background:#8A9BA8;color:#fff;font-size:9px;font-weight:700;
    vertical-align:super;cursor:help;margin-left:4px;
    font-style:normal;line-height:1;flex-shrink:0;
}}
.tip-wrap{{position:relative;display:inline-block;}}
.tip-box{{
    display:none;position:absolute;bottom:130%;left:50%;
    transform:translateX(-50%);background:#1a2e3d;color:#e8f0f5;
    padding:9px 13px;border-radius:7px;font-size:12px;line-height:1.55;
    width:300px;z-index:9999;white-space:normal;
    box-shadow:0 6px 20px rgba(0,0,0,0.28);pointer-events:none;
    font-weight:400;
}}
.tip-box::after{{
    content:'';position:absolute;top:100%;left:16px;
    border:6px solid transparent;border-top-color:#1a2e3d;
}}
/* downward-opening variant — arrow on top, box drops below */
.tip-box-down{{
    display:none;position:absolute;top:130%;left:0;transform:none;
    background:#1a2e3d;color:#e8f0f5;
    padding:12px 16px;border-radius:9px;font-size:13px;line-height:1.65;
    width:240px;z-index:9999;white-space:normal;
    box-shadow:0 8px 24px rgba(0,0,0,0.32);pointer-events:none;font-weight:400;
}}
.tip-box-down::after{{
    content:'';position:absolute;bottom:100%;left:16px;
    border:6px solid transparent;border-bottom-color:#1a2e3d;
}}
.tip-wrap:hover .tip-box-down{{display:block;}}
/* let Streamlit column wrappers pass tooltips through */
[data-testid="stColumn"],div[data-testid="column"]{{overflow:visible !important;}}
.tip-wrap:hover .tip-box{{display:block;}}
</style>
"""

def theme():
    st.markdown(CSS, unsafe_allow_html=True)

def esc(s) -> str:
    return html.escape(str(s))

def pill(state: str, text: str | None = None) -> str:
    s = STATE.get(state, STATE["unknown"])
    return (f"<span class='pill' style='background:{s['color']}1A;color:{s['color']}'>"
            f"{s['icon']} {esc(text or s['label'])}</span>")

def kpi(label, value, sub="", color=None, tip="") -> str:
    st_ = f" style='color:{color}'" if color else ""
    tip_html = (f"<span class='tip-wrap'><span class='info-sup'>?</span>"
                f"<span class='tip-box'>{esc(tip)}</span></span>") if tip else ""
    return (f"<div class='kpi'><div class='l'>{esc(label)}{tip_html}</div>"
            f"<div class='v'{st_}>{value}</div><div class='s'>{esc(sub)}</div></div>")

def section(title: str):
    st.markdown(f"<div class='sec'>{esc(title)}</div>", unsafe_allow_html=True)

def _domain(v, lo, hi):
    if lo is not None and hi is not None:
        w = hi - lo; d0, d1 = max(0, lo - w * .9), hi + w * .9
    elif hi is not None:
        d0, d1 = 0, hi * 1.7
    elif lo is not None:
        d0, d1 = lo * .3, lo * 2.4
    else:
        d0, d1 = v * .5, v * 1.5
    d0, d1 = min(d0, v * .95), max(d1, v * 1.05)
    return d0, d1

def range_strip(name, value, unit, lo, hi, state, extra="") -> str:
    d0, d1 = _domain(value, lo, hi); span = (d1 - d0) or 1
    pos = lambda x: max(0, min(100, (x - d0) / span * 100))
    a = pos(lo) if lo is not None else 0
    b = pos(hi) if hi is not None else 100
    col = STATE.get(state, STATE["unknown"])["color"]
    rng = f"ref {'' if lo is None else f'{lo:g}'}–{'' if hi is None else f'{hi:g}'} {esc(unit)}" if (lo is not None or hi is not None) else "no reference range"
    return (f"<div class='rs'><div class='rs-top'><b>{esc(name)}</b>{pill(state)}</div>"
            f"<div class='rs-track'><div class='rs-band' style='left:{a:.1f}%;width:{max(b - a, 1):.1f}%'></div>"
            f"<div class='rs-dot' style='left:{pos(value):.1f}%;--c:{col}'></div></div>"
            f"<div class='rs-foot'><span><b style='color:{col}'>{value:g}</b> {esc(unit)} {extra}</span><span>{rng}</span></div></div>")

def score_ring(score: int, size=150) -> str:
    col = STATE["normal"]["color"] if score >= 75 else STATE["borderline"]["color"] if score >= 50 else STATE["abnormal"]["color"]
    r = 52; c = 2 * 3.14159 * r; off = c * (1 - score / 100)
    return (f"<div style='display:flex;justify-content:center'><svg width='{size}' height='{size}' viewBox='0 0 130 130' role='img' aria-label='Health score {score} of 100'>"
            f"<circle cx='65' cy='65' r='{r}' fill='none' stroke='#E7EEF1' stroke-width='11'/>"
            f"<circle cx='65' cy='65' r='{r}' fill='none' stroke='{col}' stroke-width='11' stroke-linecap='round' "
            f"stroke-dasharray='{c:.1f}' stroke-dashoffset='{off:.1f}' transform='rotate(-90 65 65)'/>"
            f"<text x='65' y='66' text-anchor='middle' font-family='Bricolage Grotesque' font-weight='800' font-size='34' fill='{B['ink']}'>{score}</text>"
            f"<text x='65' y='86' text-anchor='middle' font-family='Figtree' font-size='11' fill='{B['ink_soft']}'>out of 100</text></svg></div>")

def accred_badges(light: bool = False) -> str:
    import config
    cls = "accred-badge-light" if light else "accred-badge"
    return "".join(f"<span class='{cls}'>{esc(a)}</span>" for a in config.MHL_ACCREDITATIONS)

def footer():
    import config
    badges = "".join(f"<span class='accred-badge'>{esc(a)}</span>" for a in config.MHL_ACCREDITATIONS)
    st.markdown(f"""
<div class='mhl-footer'>
  <div class='mhl-footer-name'>{esc(config.ORG_NAME)}</div>
  <div class='mhl-footer-tagline'>{esc(config.TAGLINE)}</div>
  <div class='mhl-footer-accred'>{badges}</div>
  <div class='mhl-footer-contact'>
    📍 {esc(config.MHL_LOCATIONS)}<br>
    📞 <a href='tel:{config.MHL_PHONE}'>{esc(config.MHL_PHONE)}</a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    ✉ <a href='mailto:{config.MHL_EMAIL}'>{esc(config.MHL_EMAIL)}</a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    🌐 <a href='{config.MHL_WEBSITE}' target='_blank' rel='noopener'>microhealthcare.com</a>
  </div>
  <div class='mhl-footer-legal'>
    {esc(config.DISCLAIMER)}
    <br><span class='mhl-footer-version'>MHL MEDDATA &nbsp;v{esc(config.VERSION)}</span>
  </div>
</div>
""", unsafe_allow_html=True)
