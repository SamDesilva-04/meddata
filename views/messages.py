"""Secure doctor→patient confidential messaging.

Access rules (enforced here, not by DB):
- Clinician: compose to any patient, see own sent messages.
- Patient: read-only inbox for their MRN — only their own messages, never another patient's.
- Admin: read-only view of all messages for audit.
"""
import streamlit as st
import db, ui
from i18n import t


def _user() -> dict:
    return st.session_state["user"]


# ── patient inbox ─────────────────────────────────────────────
def patient_inbox():
    u = _user()
    pid = u.get("patient_id", "")
    if not pid:
        st.info("No MRN linked to your account. Contact an admin."); return

    msgs = db.get_patient_inbox(pid)
    unread = [m for m in msgs if not m["is_read"]]

    st.title(f"📬 {t('inbox')}")
    if unread:
        st.info(f"{len(unread)} unread message{'s' if len(unread) > 1 else ''}.")
    elif not msgs:
        st.markdown("<div class='card tint muted'>Your inbox is empty. Messages from your doctor will appear here.</div>", unsafe_allow_html=True)
        return

    for m in msgs:
        cls = "msg-card unread" if not m["is_read"] else "msg-card"
        ts = m["created"].strftime("%d %b %Y, %H:%M") if hasattr(m["created"], "strftime") else str(m["created"])[:16]
        st.markdown(
            f"<div class='{cls}'>"
            f"<div class='msg-meta'>From <b>{ui.esc(m['from_name'])}</b> · {ts}</div>"
            f"<b>{ui.esc(m['subject'])}</b>"
            f"</div>",
            unsafe_allow_html=True,
        )
        with st.expander("Read message"):
            st.markdown(ui.esc(m["body"]).replace("\n", "  \n"))
            if not m["is_read"]:
                db.mark_read(m["id"])
                st.rerun()


# ── clinician compose + sent ──────────────────────────────────
def clinician_messaging():
    u = _user()
    st.title("Secure Patient Messaging")
    tab_compose, tab_sent = st.tabs(["Compose", "Sent"])

    with tab_compose:
        st.markdown("<div class='muted'>Messages are stored securely and visible only to the addressed patient.</div>",
                    unsafe_allow_html=True)
        patients = [p["patient_id"] for p in db.list_patients()]
        if not patients:
            st.info("No patients in the system yet."); return
        with st.form("compose_msg", clear_on_submit=True):
            to = st.selectbox("To (Patient MRN)", patients)
            subject = st.text_input("Subject")
            body = st.text_area("Message", height=180,
                                help="This message will appear in the patient's confidential inbox only.")
            if st.form_submit_button(t("send_msg"), type="primary"):
                if to and subject.strip() and body.strip():
                    db.send_message(u["name"], u["role"], to, subject.strip(), body.strip())
                    st.success(f"Message sent to {to}.")
                else:
                    st.warning("Please fill in all fields.")

    with tab_sent:
        sent = db.get_doctor_sent(u["name"])
        if not sent:
            st.markdown("<div class='card tint muted'>No messages sent yet.</div>", unsafe_allow_html=True)
        for m in sent:
            ts = m["created"].strftime("%d %b %Y, %H:%M") if hasattr(m["created"], "strftime") else str(m["created"])[:16]
            read_status = "✓ Read" if m["is_read"] else "● Unread"
            st.markdown(
                f"<div class='msg-card'>"
                f"<div class='msg-meta'>To <b>{ui.esc(m['to_patient'])}</b> · {ts} · {read_status}</div>"
                f"<b>{ui.esc(m['subject'])}</b>"
                f"</div>",
                unsafe_allow_html=True,
            )
            with st.expander("View"):
                st.markdown(ui.esc(m["body"]).replace("\n", "  \n"))


# ── admin audit ───────────────────────────────────────────────
def admin_messages():
    st.title("Message Audit Log")
    all_msgs = db.get_doctor_sent("")  # empty string → returns nothing; use direct query below
    rows = db._rows("SELECT * FROM messages ORDER BY created DESC")
    if not rows:
        st.info("No messages in the system."); return
    for m in rows:
        ts = str(m.get("created", ""))[:16]
        st.markdown(
            f"<div class='msg-card'>"
            f"<div class='msg-meta'><b>{ui.esc(m['from_name'])}</b> → <b>{ui.esc(m['to_patient'])}</b> · {ts}</div>"
            f"{ui.esc(m['subject'])}"
            f"</div>",
            unsafe_allow_html=True,
        )
