"""Login / sign-up page — redesigned OrangeFarm-style layout."""
import streamlit as st
import config, db, i18n, s3_logger, ui
from i18n import t

DEMO_USERS = [
    ("ashwath@mhl.test",     "Ashwath Kumar",  "patient",   "MRN1"),
    ("adarsh@mhl.test",      "Adarsh Kumar",   "family",    "MRN1"),
    ("demo.doctor@mhl.test", "Dr. Priya Nair", "clinician", ""),
    ("admin@mhl.test",       "Admin",          "admin",     ""),
]
DEMO_PASSWORD = "demo1234"

_ROLE_CFG = {
    "patient":   {"icon": "🩺", "label": t("r_patient"),   "sub": "Access your personal health records",  "color": "#0E8F8B"},
    "family":    {"icon": "👨‍👩‍👦", "label": t("r_family"),    "sub": "Monitor your loved one's health",       "color": "#8F5CF1"},
    "clinician": {"icon": "👨‍⚕️", "label": t("r_clinician"), "sub": "Clinician dashboard access",             "color": "#21B896"},
    "admin":     {"icon": "🔑", "label": t("r_admin"),     "sub": "System administration panel",           "color": "#F9740B"},
}

# ── Page-level CSS overrides for the login screen ────────────────
_LOGIN_CSS = """
<style>
/* Hide default header on login page */
[data-testid="stHeader"]{display:none!important}
.block-container{padding-top:0!important;padding-bottom:0!important;max-width:100%!important}
/* Hero panel */
.lhero{
  background:linear-gradient(160deg,#0a6e6b 0%,#063f3d 100%);
  border-radius:16px;padding:2.4rem 2rem;color:#fff;height:100%;
  display:flex;flex-direction:column;gap:1.3rem;
}
.lhero *{color:#fff!important}
.lhero h2{font-size:1.65rem;font-weight:800;line-height:1.15;letter-spacing:-.03em;margin:0}
.lhero p{font-size:.88rem;opacity:.72;line-height:1.6;margin:0}
.lhero .lbadge{display:inline-block;font-size:.68rem;font-weight:600;padding:.18rem .6rem;
  border-radius:999px;border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.1);
  color:rgba(255,255,255,.88);margin-right:.35rem}
.lhero .lfeat{display:flex;gap:.6rem;align-items:flex-start;font-size:.82rem;opacity:.8;line-height:1.5;margin:.2rem 0}
.lhero .lfeat-i{flex-shrink:0;width:24px;height:24px;border-radius:6px;background:rgba(255,255,255,.15);
  display:flex;align-items:center;justify-content:center;font-weight:800;font-size:.7rem}
/* Role selector tabs */
.role-sel{display:grid;grid-template-columns:repeat(4,1fr);gap:.3rem;
  background:#f8f9fb;border:1px solid #e8ecef;border-radius:10px;padding:.28rem;margin-bottom:1.2rem}
.rtab{display:flex;flex-direction:column;align-items:center;gap:.15rem;padding:.4rem .2rem;
  border-radius:7px;border:none;background:transparent;font-family:'Inter',sans-serif;
  font-size:.68rem;font-weight:600;color:#6b7280;cursor:pointer;transition:.12s;line-height:1.3}
.rtab .ri{font-size:.95rem}
.rtab:hover{background:#fff;color:#1a1a2e}
.rtab.active{background:#fff;color:#1a1a2e;box-shadow:0 1px 4px rgba(0,0,0,.09)}
/* Login card */
.lcard{background:#fff;border:1px solid #e8ecef;border-radius:14px;overflow:hidden;
  box-shadow:0 4px 24px rgba(11,42,67,.07)}
.lcard-top{height:4px}
.lcard-body{padding:1.6rem 1.8rem}
.lcard-title{font-size:1.25rem;font-weight:800;letter-spacing:-.025em;margin-bottom:.18rem}
.lcard-sub{font-size:.82rem;color:#6b7280;margin-bottom:1.1rem}
/* Demo box */
.demo-box{background:#f8f9fb;border:1px solid #e8ecef;border-radius:8px;padding:.7rem .85rem;margin-top:1rem}
.demo-box p{font-size:.72rem;color:#6b7280;font-weight:600;margin-bottom:.45rem}
/* Signup note */
.signup-note{font-size:.8rem;color:#6b7280;line-height:1.55;margin-bottom:1rem;
  background:#f8f9fb;border-radius:8px;padding:.65rem .85rem;border:1px solid #e8ecef}
</style>
"""

def _hero() -> str:
    strips = (ui.range_strip("HbA1c", 7.1, "%", 4.0, 5.6, "abnormal", "· up 15%")
              + ui.range_strip("LDL Cholesterol", 128, "mg/dL", None, 100, "abnormal", "· down 10%")
              + ui.range_strip("eGFR", 65, "mL/min/1.73m²", 60, 90, "borderline", "· stable"))
    accred = "".join(f"<span class='lbadge'>{ui.esc(a)}</span>" for a in config.MHL_ACCREDITATIONS)
    feats = [
        ("P", "Patients see every result against its reference range, with plain-language AI guidance."),
        ("C", "Clinicians triage a whole cohort and open a 360° view in one click."),
        ("A", "Secure inbox: doctors send confidential messages directly to patients."),
    ]
    feat_html = "".join(
        f"<div class='lfeat'><span class='lfeat-i'>{a}</span><span>{b}</span></div>"
        for a, b in feats
    )
    tekno_uri = ui.tekno_logo_uri(dark=False)
    return f"""
<div class='lhero'>
  <div>
    <img src='{tekno_uri}' style='height:40px;margin-bottom:.7rem;display:block;filter:brightness(0) invert(1)'/>
    <h2>Your lab results,<br>told as a story<br>over time.</h2>
    <p style='margin-top:.5rem'>{ui.esc(config.TAGLINE)}</p>
  </div>
  <div>{accred}</div>
  <div style='display:flex;flex-direction:column;gap:.35rem'>{strips}</div>
  <div style='display:flex;flex-direction:column;gap:.3rem'>{feat_html}</div>
  <div style='margin-top:auto;font-size:.68rem;opacity:.35'>
    Doha, Qatar · Kozhikode, Kerala · Dubai, UAE
  </div>
</div>
"""

def _login(email: str, pw: str):
    u = db.verify_user(email, pw)
    if u:
        st.session_state["user"] = u
        try:
            s3_logger.log_event("login", u.get("email", ""), role=u.get("role", ""),
                                name=u.get("name", ""))
            db.log_audit(u.get("email", ""), "login", patient_id=u.get("patient_id", ""))
        except Exception:
            pass
        st.rerun()
    else:
        try:
            s3_logger.log_event("login_failed", email)
            db.log_audit(email, "login_failed")
        except Exception:
            pass
        st.error("Email or password is incorrect.")

def show():
    st.markdown(_LOGIN_CSS, unsafe_allow_html=True)

    left, right = st.columns([1.1, 1], gap="large")

    # ── Left: hero ───────────────────────────────────────────────
    left.markdown(_hero(), unsafe_allow_html=True)

    # ── Right: form ──────────────────────────────────────────────
    with right:
        # Language picker
        i18n.picker()

        # Role selector — purely visual, no logic change
        active_role = st.session_state.get("_login_role", "patient")
        role_html = "<div class='role-sel'>"
        for role_key, cfg in _ROLE_CFG.items():
            active_cls = "active" if role_key == active_role else ""
            role_html += (
                f"<button class='rtab {active_cls}' "
                f"onclick=\"document.querySelectorAll('.rtab').forEach(b=>b.classList.remove('active'));"
                f"this.classList.add('active')\">"
                f"<span class='ri'>{cfg['icon']}</span>{cfg['label']}</button>"
            )
        role_html += "</div>"

        # Card accent color driven by selected role
        accent = _ROLE_CFG[active_role]["color"]
        sub    = _ROLE_CFG[active_role]["sub"]

        st.markdown(
            f"<div class='lcard'>"
            f"<div class='lcard-top' style='background:{accent}'></div>"
            f"<div class='lcard-body'>"
            f"{role_html}"
            f"<div class='lcard-title'>Welcome back</div>"
            f"<div class='lcard-sub'>{ui.esc(sub)}</div>",
            unsafe_allow_html=True,
        )

        tab_in, tab_up = st.tabs([t("signin"), t("signup")])

        with tab_in:
            with st.form("login"):
                e = st.text_input(t("email"))
                p = st.text_input(t("password"), type="password")
                if st.form_submit_button(
                    t("signin"), type="primary", use_container_width=True
                ):
                    _login(e, p)

            st.markdown(
                "<div class='demo-box'>"
                "<p>Demo accounts · password: <strong>demo1234</strong></p>",
                unsafe_allow_html=True,
            )
            cols = st.columns(2)
            labels = [t("r_patient"), t("r_family"), t("r_clinician"), t("r_admin")]
            for i, (c, (em, _n, _r, _p), lbl) in enumerate(
                zip(cols * 2, DEMO_USERS, labels)
            ):
                if c.button(lbl, key=f"demo_{_r}", use_container_width=True):
                    _login(em, DEMO_PASSWORD)
            st.markdown("</div>", unsafe_allow_html=True)

        with tab_up:
            st.markdown(
                "<div class='signup-note'>"
                "Create a new patient account. Family, clinician and admin accounts "
                "are created by MHL staff."
                "</div>",
                unsafe_allow_html=True,
            )
            with st.form("signup"):
                n      = st.text_input(t("name"))
                e      = st.text_input(t("email"), key="su_e")
                pid_in = st.text_input(
                    t("pid") + " (optional)",
                    help="If you already have an MRN from MHL, enter it. Otherwise we'll assign one.",
                )
                p = st.text_input(
                    t("password"), type="password", key="su_p",
                    help="At least 6 characters.",
                )
                if st.form_submit_button(
                    t("signup"), type="primary", use_container_width=True
                ):
                    pid = pid_in.strip() or db.next_mrn()
                    ok, msg = db.create_user(e, p, n, "patient", pid)
                    if ok:
                        try:
                            s3_logger.log_event("signup", e, name=n, patient_id=pid)
                            db.log_audit(e, "signup", patient_id=pid)
                        except Exception:
                            pass
                        st.success(
                            f"{msg} Your Patient ID is **{pid}** — save it. Sign in to continue."
                        )
                    else:
                        st.error(msg)

        st.markdown("</div></div>", unsafe_allow_html=True)
