"""Admin console: user management, CSV import, message audit."""
import io
import pandas as pd
import streamlit as st
import db, ingest, ui
from i18n import t
from views.messages import admin_messages
from config import ROLES


def console():
    st.title("Admin console")
    t1, t2, t3 = st.tabs(["Users", "Data import", "Message audit"])

    with t1:
        ui.section("All users")
        users = db.list_users()
        if users:
            df = pd.DataFrame(users)
            ev = st.dataframe(df, hide_index=True, use_container_width=True,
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
        admin_messages()
