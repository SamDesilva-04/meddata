"""Theme, brand mark and reusable HTML components (MHL MEDDATA)."""
from __future__ import annotations
import base64, html
from pathlib import Path
import streamlit as st
from config import BRAND as B, STATE

_LOGO_PNG = Path(__file__).resolve().parent / "assets" / "logo.png"
_TEKNO_LIGHT = Path(__file__).resolve().parent / "assets" / "tekno-light.png"
_TEKNO_DARK  = Path(__file__).resolve().parent / "assets" / "tekno-dark.png"

def tekno_logo_uri(dark: bool = False) -> str:
    p = _TEKNO_DARK if dark else _TEKNO_LIGHT
    if p.exists():
        return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    return mark_uri()

def mark_svg(size=34, light=False) -> str:
    c1, c2 = (B["aqua"], "#fff") if light else (B["teal"], B["ink"])
    return (f"<svg width='{size}' height='{size}' viewBox='0 0 40 40' fill='none'>"
            f"<path d='M20 3C20 3 7 17 7 26a13 13 0 0 0 26 0C33 17 20 3 20 3Z' fill='{c1}'/>"
            f"<circle cx='20' cy='26' r='7' fill='none' stroke='{c2}' stroke-width='2.4'/>"
            f"<circle cx='20' cy='26' r='2.2' fill='{c2}'/></svg>")

def mark_uri() -> str:
    return 'data:image/svg+xml;base64,' + base64.b64encode(
        mark_svg(80).replace('<svg ', "<svg xmlns='http://www.w3.org/2000/svg' ").encode()).decode()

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
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{{
  --ink:{B['ink']};--ink2:{B['ink_soft']};--ink3:#9ca3af;
  --teal:{B['teal']};--teal-d:{B['teal_dark']};--aqua:{B['aqua']};
  --mist:{B['mist']};--paper:#f8f9fb;--line:#e8ecef;--white:#fff;
}}
html,body,[class*="st-"],.stApp{{font-family:'Inter',system-ui,sans-serif;color:var(--ink) !important;}}
[data-testid="stIconMaterial"],.material-symbols-rounded,[class*="material-symbols"]{{font-family:'Material Symbols Rounded'!important;}}
.stApp{{background:var(--paper) !important;color:var(--ink) !important;}}
h1,h2,h3,.disp{{font-family:'Inter',sans-serif!important;letter-spacing:-.025em;font-weight:800;color:var(--ink);}}
/* Topbar */
[data-testid="stHeader"]{{background:rgba(248,249,251,.96) !important;backdrop-filter:blur(8px);border-bottom:1px solid var(--line);}}
#MainMenu,footer,[data-testid="stAppDeployButton"]{{visibility:hidden;}}
.block-container{{padding-top:1.5rem;max-width:1280px;}}
/* ── Sidebar — clean white OrangeFarm style ── */
[data-testid="stSidebar"]{{background:var(--white) !important;border-right:1px solid var(--line) !important;min-width:220px;}}
/* Nav links in sidebar */
[data-testid="stSidebarNavItems"] a,
[data-testid="stSidebarNavLink"]{{
  display:flex !important;align-items:center !important;gap:.6rem !important;
  border-radius:8px !important;font-weight:500 !important;font-size:.875rem !important;
  color:var(--ink2) !important;padding:.5rem .75rem !important;margin:.1rem 0 !important;
  text-decoration:none !important;transition:.12s !important;}}
[data-testid="stSidebarNavItems"] a:hover,
[data-testid="stSidebarNavLink"]:hover{{
  background:var(--paper) !important;color:var(--ink) !important;}}
[data-testid="stSidebarNavItems"] [aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"]{{
  background:#EBF5F4 !important;color:var(--teal-d) !important;font-weight:600 !important;}}
/* Nav section label (role group header) */
[data-testid="stSidebarNavSeparator"]{{display:none !important;}}
/* Logo area */
[data-testid="stSidebarHeader"]{{padding:1rem 1rem .5rem !important;border-bottom:1px solid var(--line) !important;}}
/* Force light inputs */
input,textarea,[data-baseweb="input"] input,[data-baseweb="textarea"] textarea,
[data-baseweb="base-input"] input{{
  background:var(--white) !important;color:var(--ink) !important;
  border-color:var(--line) !important;border-radius:8px !important;}}
[data-baseweb="input"],[data-baseweb="base-input"]{{background:var(--white) !important;border-color:var(--line) !important;border-radius:8px !important;}}
[data-baseweb="select"] > div{{background:var(--white) !important;color:var(--ink) !important;border-color:var(--line) !important;border-radius:8px !important;}}
div[data-baseweb="popover"] ul{{background:var(--white) !important;}}
div[data-baseweb="popover"] li{{color:var(--ink) !important;}}
label,[data-testid="stWidgetLabel"] *,.stMarkdown p,.stMarkdown li{{color:var(--ink) !important;}}
/* Brand */
.brand{{display:inline-flex;align-items:center;gap:.6rem;}}
.brand-t{{display:flex;flex-direction:column;line-height:1.05;font-family:'Inter',sans-serif;}}
.brand-t b{{font-size:1rem;font-weight:800;letter-spacing:-.01em;}}
.brand-t i{{font-style:normal;font-size:.7rem;font-weight:500;color:var(--ink2);}}
/* Buttons */
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button{{
  background:var(--white) !important;color:var(--ink) !important;
  border-radius:8px !important;font-weight:600 !important;font-size:.88rem !important;
  border:1.5px solid var(--line) !important;padding:.42rem 1.1rem !important;transition:all .12s;}}
.stButton>button[kind="primary"],[data-testid="stFormSubmitButton"]>button{{
  background:var(--teal) !important;border-color:var(--teal) !important;color:#fff !important;}}
.stButton>button:hover{{border-color:var(--teal) !important;color:#fff !important;background:var(--teal-d) !important;}}
/* Tabs */
.stTabs [data-baseweb="tab-list"]{{gap:.2rem;border-bottom:2px solid var(--line);background:transparent !important;}}
.stTabs [data-baseweb="tab"]{{font-weight:600;font-size:.88rem;padding:.5rem .95rem;color:var(--ink2) !important;background:transparent !important;}}
.stTabs [aria-selected="true"]{{color:var(--teal-d) !important;}}
.stTabs [data-baseweb="tab-highlight"]{{background:var(--teal);height:2px;}}
/* Cards */
.card{{background:var(--white);border:1px solid var(--line);border-radius:12px;padding:1.1rem 1.25rem;}}
.card.tint{{background:var(--mist);border-color:transparent;}}
/* KPI — OrangeFarm large-number style */
.kpi{{background:var(--white);border:1px solid var(--line);border-radius:12px;padding:1.1rem 1.3rem;height:100%;}}
.kpi .l{{font-size:.78rem;font-weight:500;color:var(--ink2);margin-bottom:.45rem;letter-spacing:.01em;}}
.kpi .v{{font-family:'Inter',sans-serif;font-size:2rem;font-weight:800;line-height:1.1;letter-spacing:-.035em;white-space:nowrap;}}
.kpi .s{{font-size:.75rem;color:var(--ink3);margin-top:.3rem;}}
/* Pills */
.pill{{display:inline-flex;align-items:center;gap:.3rem;font-size:.72rem;font-weight:700;padding:.15rem .55rem;border-radius:999px;}}
/* Section headers */
.sec{{font-family:'Inter',sans-serif;font-weight:700;font-size:.92rem;letter-spacing:.04em;text-transform:uppercase;color:var(--ink2);margin:1.5rem 0 .55rem;}}
.muted{{color:var(--ink2);font-size:.88rem;}}
/* Range strips */
.rs{{background:var(--white);border:1px solid var(--line);border-radius:10px;padding:.75rem 1rem;margin-bottom:.55rem;}}
.rs-top{{display:flex;justify-content:space-between;align-items:center;gap:.5rem;}}
.rs-top b{{font-weight:600;font-size:.9rem;}}
.rs-foot{{display:flex;justify-content:space-between;font-size:.75rem;color:var(--ink2);margin-top:.35rem;}}
.rs-track{{position:relative;height:8px;border-radius:99px;background:#E7EEF1;margin-top:.55rem;}}
.rs-band{{position:absolute;top:0;bottom:0;border-radius:99px;background:{STATE['normal']['color']}22;border:1px solid {STATE['normal']['color']}55;}}
.rs-dot{{position:absolute;top:50%;width:14px;height:14px;border-radius:50%;border:2.5px solid #fff;box-shadow:0 0 0 1.5px var(--c);background:var(--c);transform:translate(-50%,-50%);transition:left .9s cubic-bezier(.2,.8,.2,1);}}
.alertbox{{border-left:4px solid {STATE['critical']['color']};background:#FDF1F3;border-radius:8px;padding:.65rem 1rem;margin:.3rem 0;font-size:.88rem;}}
.note{{border-left:3px solid var(--teal);background:var(--white);border-radius:8px;padding:.65rem 1rem;margin:.5rem 0;border:1px solid var(--line);border-left:3px solid var(--teal);}}
.msg-card{{background:var(--white);border:1px solid var(--line);border-radius:10px;padding:.9rem 1.1rem;margin:.45rem 0;}}
.msg-card.unread{{border-left:3px solid var(--teal);background:var(--mist);}}
.msg-meta{{font-size:.78rem;color:var(--ink2);margin-bottom:.25rem;}}
/* Login hero panel */
.hero{{background:linear-gradient(160deg,{B['teal_dark']} 0%,#063f3d 100%);
border-radius:20px;padding:2.4rem 2.6rem;color:#fff !important;overflow:visible;position:relative;}}
.hero *{{color:#fff !important;}}
.hero h1{{color:#fff !important;font-size:clamp(1.6rem,3vw,2.4rem);line-height:1.15;margin:.8rem 0 .6rem;font-weight:800;letter-spacing:-.03em;}}
.hero p{{color:rgba(255,255,255,.75) !important;font-size:.92rem;max-width:34rem;line-height:1.6;}}
.hero .rs{{background:rgba(255,255,255,.07) !important;border-color:rgba(255,255,255,.12) !important;border-radius:9px !important;}}
.hero .rs-top b,.hero .rs-foot span,.hero .rs-top *{{color:#fff !important;}}
.hero .rs-track{{background:rgba(255,255,255,.14) !important;}}
.feat{{display:flex;gap:.65rem;align-items:flex-start;margin:.5rem 0;font-size:.85rem;}}
.feat span{{color:rgba(255,255,255,.8) !important;line-height:1.5;}}
.feat span.i{{background:rgba(255,255,255,.15);color:#fff !important;border-radius:7px;padding:.12rem .45rem;font-weight:700;font-size:.75rem;flex-shrink:0;}}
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

/* ── Correlation hint card (light mode default) ──── */
.corr-hint{{
    background:#FFF4E5;border-left:4px solid #F4A925;
    border-radius:10px;padding:.75rem 1rem;margin:.4rem 0;font-size:13.5px;color:{B['ink']};
}}
.corr-hint .corr-desc{{color:#5A6670;}}

/* ── Appointment banner (patient dashboard) ──────── */
.appt-banner{{
    border-radius:8px;padding:.55rem 1rem;margin:.6rem 0;font-size:14px;
    border-left:3px solid var(--teal);background:rgba(14,143,139,.12);color:{B['ink']};
}}
.appt-banner.urgent{{border-left-color:#E4572E;background:#E4572E18;}}
.appt-banner.soon{{border-left-color:#D99A0B;background:#D99A0B18;}}
.appt-banner.today{{border-left-color:#1E9E6A;background:#1E9E6A18;}}

/* ── Print-friendly CSS ─────────────────────────────── */
@media print {{
    [data-testid="stSidebar"],[data-testid="stHeader"],[data-testid="stToolbar"],
    .stButton,.stDownloadButton,[data-testid="stFormSubmitButton"],
    .info-sup,.tip-wrap,.mhl-footer-version{{display:none !important;}}
    .block-container{{padding:0 !important;max-width:100% !important;}}
    .stApp,.hero,.card,.kpi{{background:#fff !important;color:#000 !important;
        box-shadow:none !important;border:1px solid #ccc !important;}}
    .hero *{{color:#000 !important;}}
    .alertbox{{border-left:3px solid #000 !important;background:#fff !important;}}
    a{{color:#000 !important;text-decoration:underline;}}
    @page{{margin:1.2cm;}}
}}
</style>
"""

# ── Dark mode CSS (injected on demand) ────────────────
# Color palette: bg=#0E1B24 surface=#162B38 raised=#1A3240 line=#2A4556 text=#E6EEF2 muted=#8AA6B8 teal=#2BB4AC amber=#F4A925 red=#FF6B5A green=#3DCF8E
DARK_CSS = """
<style>
/* Base surfaces */
.stApp,html,body{background:#0E1B24 !important;color:#E6EEF2 !important;}
body *::selection{background:#2BB4AC55;}
[data-testid="stSidebar"]{background:#13232F !important;border-right:1px solid #1E3443 !important;}
[data-testid="stHeader"]{background:rgba(14,27,36,.95) !important;border-bottom:1px solid #1E3443 !important;}
[data-testid="stMain"]{background:#0E1B24 !important;}

/* Headings, paragraphs, captions, labels — ensure light text */
h1,h2,h3,h4,h5,h6,.disp,.sec,label,p,li,span,div,
.stMarkdown,.stMarkdown p,.stMarkdown li,.stMarkdown strong,
[data-testid="stWidgetLabel"] *,[data-testid="stCaptionContainer"] *,
[data-testid="stMarkdownContainer"] *{color:#E6EEF2 !important;}
.muted,.kpi .l,.kpi .s,.rs-foot,.rs-foot span,.mhl-footer-tagline,
.mhl-footer-contact,.mhl-footer-legal{color:#8AA6B8 !important;}
small,caption{color:#8AA6B8 !important;}

/* Cards, KPI, range-strips, notes, messages */
.card,.kpi,.rs,.note,.msg-card{
    background:#162B38 !important;border:1px solid #1E3443 !important;color:#E6EEF2 !important;
    box-shadow:0 1px 2px rgba(0,0,0,.35) !important;
}
.card.tint{background:#1A3240 !important;}
.kpi .v{color:#E6EEF2 !important;}
.rs-track{background:#0E1B24 !important;border:1px solid #1E3443;}
.rs-dot{box-shadow:0 0 0 1.5px var(--c);border-color:#162B38 !important;}

/* Alert + correlation + appointment banners */
.alertbox{background:#2A1620 !important;border-left:4px solid #FF6B5A !important;color:#FFB8AF !important;}
.corr-hint{background:#2B2311 !important;border-left:4px solid #F4A925 !important;color:#F2E8CC !important;}
.corr-hint .corr-desc{color:#CBB98A !important;}
.appt-banner{background:rgba(43,180,172,.18) !important;color:#CFF1EE !important;}
.appt-banner.urgent{background:#3A1C16 !important;color:#FFB8AF !important;}
.appt-banner.soon{background:#2B2311 !important;color:#F2E8CC !important;}
.appt-banner.today{background:#122B20 !important;color:#B9EACE !important;}

/* Pills — keep colour tint but adjust contrast */
.pill{filter:brightness(1.15);}

/* Buttons */
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button{
    background:#1A3240 !important;color:#E6EEF2 !important;border:1.5px solid #2A4556 !important;
}
.stButton>button:hover,.stDownloadButton>button:hover{
    background:#234557 !important;border-color:#2BB4AC !important;color:#E6EEF2 !important;
}
.stButton>button[kind="primary"],[data-testid="stFormSubmitButton"]>button{
    background:#2BB4AC !important;border-color:#2BB4AC !important;color:#06202A !important;
}
.stButton>button[kind="primary"]:hover,[data-testid="stFormSubmitButton"]>button:hover{
    background:#1AA09B !important;border-color:#1AA09B !important;color:#fff !important;
}

/* Inputs, selects, textareas, number inputs */
input,textarea,
[data-baseweb="input"],[data-baseweb="input"] input,
[data-baseweb="base-input"],[data-baseweb="base-input"] input,
[data-baseweb="textarea"],[data-baseweb="textarea"] textarea,
[data-baseweb="select"] > div,[data-baseweb="select"] input{
    background:#162B38 !important;color:#E6EEF2 !important;border-color:#2A4556 !important;
    caret-color:#E6EEF2 !important;
}
input::placeholder,textarea::placeholder{color:#6A8294 !important;}
div[data-baseweb="popover"] *, div[data-baseweb="popover"] ul,
div[data-baseweb="popover"] li{background:#162B38 !important;color:#E6EEF2 !important;}
div[data-baseweb="popover"] li:hover{background:#234557 !important;}

/* Toggles, checkboxes, radios */
[data-testid="stCheckbox"] *,[data-baseweb="checkbox"] *{color:#E6EEF2 !important;}
.stSlider [data-baseweb="slider"] > div:first-child{background:#1E3443 !important;}

/* Tabs */
.stTabs [data-baseweb="tab-list"]{border-bottom-color:#1E3443 !important;}
.stTabs [data-baseweb="tab"]{color:#8AA6B8 !important;}
.stTabs [aria-selected="true"]{color:#2BB4AC !important;}
.stTabs [data-baseweb="tab-highlight"]{background:#2BB4AC !important;}

/* Expanders + containers */
[data-testid="stExpander"]{background:#162B38 !important;border-color:#1E3443 !important;}
[data-testid="stExpander"] summary{color:#E6EEF2 !important;}
[data-testid="stPopover"] > div{background:#162B38 !important;}

/* Dataframes / tables */
[data-testid="stDataFrame"],[data-testid="stTable"]{background:#162B38 !important;}
[data-testid="stDataFrame"] *{color:#E6EEF2 !important;}
[data-testid="stDataFrame"] [role="columnheader"]{background:#1A3240 !important;}
[data-testid="stDataFrame"] [role="row"]{border-color:#1E3443 !important;}

/* File uploader */
[data-testid="stFileUploader"] section{
    background:#162B38 !important;border-color:#2A4556 !important;color:#E6EEF2 !important;
}

/* Alerts (st.info / st.success / st.warning / st.error) */
[data-testid="stAlert"]{background:#162B38 !important;color:#E6EEF2 !important;border-color:#1E3443 !important;}

/* Tooltip bubbles — keep dark; already dark in light mode */
.tip-box,.tip-box-down{background:#061018 !important;color:#E6EEF2 !important;}

/* Footer */
.mhl-footer{border-top-color:#1E3443 !important;}
.mhl-footer-name{color:#E6EEF2 !important;}
.accred-badge{border-color:#2BB4AC !important;color:#2BB4AC !important;background:rgba(43,180,172,.1) !important;}
.mhl-footer-version{background:#1A3240 !important;color:#8AA6B8 !important;border-color:#2A4556 !important;}

/* Sidebar divider */
hr{border-color:#1E3443 !important;}

/* Links */
a{color:#5FD4CB !important;}
a:hover{color:#8EEAE4 !important;}

/* Plotly chart paper (make background transparent so dark bg shows) */
.js-plotly-plot .plotly{background:transparent !important;}
.js-plotly-plot .plotly text{fill:#E6EEF2 !important;}

/* Metric widgets */
[data-testid="stMetric"]{background:#162B38 !important;padding:1rem;border-radius:12px;border:1px solid #1E3443 !important;}
[data-testid="stMetricValue"],[data-testid="stMetricLabel"],[data-testid="stMetricDelta"]{color:#E6EEF2 !important;}

/* Spinners */
[data-testid="stSpinner"] *{color:#2BB4AC !important;}

/* Segmented control */
[data-testid="stSegmentedControl"] button{background:#1A3240 !important;color:#E6EEF2 !important;border-color:#2A4556 !important;}
[data-testid="stSegmentedControl"] button[aria-pressed="true"]{background:#2BB4AC !important;color:#06202A !important;}
</style>
"""

MOBILE_CSS = """
<style>
/* ── Mobile-first responsive layer ───────────────────────────────────── */
/* Viewport meta via Streamlit — force proper mobile scaling */
@viewport { width: device-width; }

/* Phones (<= 640px) */
@media (max-width: 640px) {
  /* Compact top & side padding, bigger font base */
  .block-container { padding: 1rem .75rem 2rem !important; max-width: 100% !important; }
  html, body, [class*="st-"], .stApp { font-size: 15px !important; }

  /* Headings scale down */
  h1 { font-size: 1.5rem !important; line-height: 1.2 !important; }
  h2 { font-size: 1.25rem !important; }
  h3 { font-size: 1.1rem !important; }

  /* Collapse all st.columns to single column on phone */
  [data-testid="stHorizontalBlock"] {
    flex-direction: column !important;
    gap: .6rem !important;
  }
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [data-testid="stHorizontalBlock"] > [data-testid="column"] {
    width: 100% !important;
    flex: 0 0 100% !important;
    min-width: 0 !important;
  }

  /* KPI cards full-width, extra spacing */
  .card, .kpi-card { padding: .9rem 1rem !important; margin-bottom: .5rem !important; }

  /* Bigger buttons for touch */
  .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    min-height: 44px !important;
    padding: .55rem .9rem !important;
    font-size: .95rem !important;
    width: 100% !important;
  }

  /* Inputs: larger hit area */
  input, textarea, select,
  [data-baseweb="input"] input,
  [data-baseweb="base-input"] input {
    min-height: 44px !important;
    font-size: 16px !important;  /* prevents iOS zoom-on-focus */
  }

  /* Dataframes: horizontal scroll */
  [data-testid="stDataFrame"] { overflow-x: auto !important; -webkit-overflow-scrolling: touch; }

  /* Plotly charts shrink */
  [data-testid="stPlotlyChart"] { width: 100% !important; }

  /* Tabs: wrap + smaller */
  [data-baseweb="tab-list"] {
    overflow-x: auto !important;
    flex-wrap: nowrap !important;
    -webkit-overflow-scrolling: touch;
  }
  [data-baseweb="tab"] {
    padding: .5rem .8rem !important;
    font-size: .85rem !important;
    flex-shrink: 0 !important;
  }

  /* Sidebar: full width when open */
  [data-testid="stSidebar"] {
    min-width: 85vw !important;
    max-width: 85vw !important;
  }
  [data-testid="stSidebar"] [data-testid="stSidebarNav"] {
    padding-top: 2rem !important;
  }

  /* Chat input sits bottom */
  [data-testid="stChatInput"] {
    position: sticky !important;
    bottom: 0 !important;
    background: var(--paper, #f8f9fb) !important;
    padding-top: .5rem !important;
    z-index: 50 !important;
  }

  /* KPIs get bigger tap target */
  .kpi { padding: .8rem 1rem !important; }
  .kpi-val { font-size: 1.4rem !important; }

  /* Hero score ring: smaller */
  .score-ring { width: 90px !important; height: 90px !important; }
  .score-ring text { font-size: 18px !important; }

  /* Range strips wrap cleanly */
  .range-strip { padding: .6rem .75rem !important; }

  /* Hide the Streamlit footer for more space */
  footer { visibility: hidden !important; height: 0 !important; }

  /* Markdown tables scroll */
  .stMarkdown table { display: block !important; overflow-x: auto !important; white-space: nowrap !important; }
}

/* Tablet (641-1024px) — slightly tighter but keep 2-col */
@media (min-width: 641px) and (max-width: 1024px) {
  .block-container { padding: 1.25rem 1.5rem 2rem !important; max-width: 100% !important; }
  .stButton > button { min-height: 40px !important; }
}

/* Larger tap targets for touch devices regardless of width */
@media (hover: none) and (pointer: coarse) {
  .stButton > button { min-height: 44px !important; }
  [data-testid="stSidebarNavLink"] { padding: .7rem .75rem !important; }
}
</style>
"""

def theme():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(MOBILE_CSS, unsafe_allow_html=True)
    if st.session_state.get("dark_mode", False):
        st.markdown(DARK_CSS, unsafe_allow_html=True)


def dark_mode_toggle():
    """Sidebar toggle for dark mode. Call once in sidebar."""
    current = st.session_state.get("dark_mode", False)
    new = st.toggle("🌙 Dark mode", value=current, key="_dm_tog")
    if new != current:
        st.session_state["dark_mode"] = new
        st.rerun()


def shortcuts_panel():
    """Floating keyboard shortcuts popover for clinicians."""
    with st.popover("⌨️ Shortcuts", use_container_width=True):
        st.markdown("""
**Navigation**
- `/` — Jump to patient search
- `Esc` — Close any popover
- `Tab` — Move between fields

**Quick actions**
- `Ctrl+P` — Print current view
- `Ctrl+F` — Find on page

**Tips**
- Click any **? icon** to see what a metric means
- Charts are zoomable — drag to select a range
- Right-click any chart to download as image
""")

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
            f"<circle cx='65' cy='65' r='{r}' fill='none' stroke='#e8ecef' stroke-width='10'/>"
            f"<circle cx='65' cy='65' r='{r}' fill='none' stroke='{col}' stroke-width='10' stroke-linecap='round' "
            f"stroke-dasharray='{c:.1f}' stroke-dashoffset='{off:.1f}' transform='rotate(-90 65 65)'/>"
            f"<text x='65' y='66' text-anchor='middle' font-family='Inter' font-weight='800' font-size='34' fill='{B['ink']}'>{score}</text>"
            f"<text x='65' y='84' text-anchor='middle' font-family='Inter' font-size='11' fill='{B['ink_soft']}'>out of 100</text></svg></div>")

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
