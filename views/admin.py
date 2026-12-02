"""Admin console: user management, CSV import, message audit, appointments, audit log."""
import io
import pandas as pd
import streamlit as st
import db, ingest, notifier, ui
from i18n import t
from views.messages import admin_messages
from config import ROLES


def console():
    st.title("Admin console")
    t1, t2, t3, t4, t5 = st.tabs(["Users", "Data import", "Appointments", "Audit log", "Message audit"])

    with t1:
        ui.section("All users")
        users = db.list_users()
        if users:
            df = pd.DataFrame(users)
            ev = st.dataframe(df, hide_index=True, width="stretch",
                              on_select="rerun", selection_mode="single-row")
            sel = ev.selection.rows
            if sel:
                email = df.loc[sel[0], "email"]
                new_role = st.selectbox("Change role", ROLES, index=ROLES.index(df.loc[sel[0], "role"]), key="role_sel")
                if st.button("Apply", type="primary"):
                    db.set_role(email, new_role)
                    st.success(f"Role for {email} updated to {new_role}.")
                    st.rerun()
        else:
            st.info("No users yet.")

    with t2:
        ui.section("Bulk CSV import")
        st.markdown("""
**Long format** expects columns: `Mrno`, `Record_Date`, `PARAMETER_NAME`, `PARAMETER_VALUE`

**Wide format** expects columns: `patient_id`, `glucose_status`, `visit_date`, then biomarker columns:
`fasting_glucose_mg_dL`, `hba1c_percent`, `ldl_cholesterol_mg_dL`, etc.
        """)
        f = st.file_uploader("Upload CSV", type=["csv"])
        fmt = st.radio("Format", ["Long (MHL standard)", "Wide (cohort)"], horizontal=True)
        if f and st.button("Import", type="primary"):
            df = pd.read_csv(io.BytesIO(f.getvalue()))
            try:
                if "Long" in fmt:
                    saved, skipped = ingest.import_long_csv(df)
                    st.success(f"Imported {saved} readings. Skipped {skipped} unrecognised rows.")
                else:
                    n = ingest.import_wide_csv(df)
                    st.success(f"Imported {n} readings.")
            except Exception as e:
                st.error(str(e))

    with t3:
        ui.section("Upcoming appointments (next 7 days)")
        days = st.slider("Days ahead", 1, 30, 7, key="appt_days")
        appts = notifier.upcoming_appointments(days)
        if not appts:
            st.info(f"No appointments in the next {days} days.")
        else:
            st.markdown(
                f"<div class='muted'>{len(appts)} patient(s) with appointments in the next {days} days."
                f"{' ' if notifier._smtp_enabled() else ' <b>SMTP not configured</b> — reminders will be logged only.'}</div>",
                unsafe_allow_html=True,
            )
            if st.button(f"📧 Send reminders to all ({len(appts)})", type="primary"):
                with st.spinner("Sending…"):
                    results = notifier.send_all_due(days)
                for r in results:
                    (st.success if r["ok"] else st.warning)(f"{r['patient_id']} — {r['message']}")
            st.divider()
            for p in appts:
                c1, c2, c3 = st.columns([3, 1, 1.4])
                when = "today" if p["days_away"] == 0 else "tomorrow" if p["days_away"] == 1 else f"in {p['days_away']} days"
                c1.markdown(f"**{p.get('name', p['patient_id'])}** · MRN {p['patient_id']}<br>"
                            f"<span class='muted'>📧 {p.get('email') or 'no email'} · "
                            f"Appointment: {p['next_appointment']} ({when})</span>",
                            unsafe_allow_html=True)
                if c2.button("Send", key=f"send_{p['patient_id']}", use_container_width=True):
                    ok, msg = notifier.send_reminder(p)
                    (st.success if ok else st.warning)(msg)

    with t4:
        ui.section("Audit log (last 500 events)")
        entries = db.list_audit(500)
        if entries:
            df_audit = pd.DataFrame(entries)
            st.dataframe(df_audit[["created", "user_email", "action", "patient_id", "detail"]],
                         hide_index=True, width="stretch")
        else:
            st.info("No audit events yet.")

    with t5:
        admin_messages()
