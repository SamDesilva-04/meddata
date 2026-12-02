"""Email + in-app appointment reminders.

Sends via SMTP if SMTP_HOST/SMTP_USER/SMTP_PASS are set in env,
otherwise logs the would-be email to audit log and S3 (demo mode).
"""
from __future__ import annotations
import os, smtplib
from datetime import date, timedelta
from email.mime.text import MIMEText

import db, s3_logger, config

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
SMTP_FROM = os.getenv("SMTP_FROM", "noreply@microhealthcare.com")


def _smtp_enabled() -> bool:
    return bool(SMTP_HOST and SMTP_USER and SMTP_PASS)


def upcoming_appointments(days: int = 7) -> list[dict]:
    """Patients with an appointment in the next <days> days (inclusive of today)."""
    today = date.today()
    horizon = today + timedelta(days=days)
    out = []
    for p in db.list_patients():
        appt = p.get("next_appointment")
        if not appt:
            continue
        try:
            import pandas as pd
            d = pd.to_datetime(appt).date()
            if today <= d <= horizon:
                user_rows = db._rows("SELECT email,name FROM users WHERE patient_id=? AND role='patient'",
                                     (p["patient_id"],))
                p["email"] = user_rows[0]["email"] if user_rows else ""
                p["name"] = user_rows[0]["name"] if user_rows else p["patient_id"]
                p["days_away"] = (d - today).days
                out.append(p)
        except Exception:
            continue
    return sorted(out, key=lambda x: x["days_away"])


def _compose(patient: dict) -> tuple[str, str]:
    days = patient["days_away"]
    when = ("today" if days == 0 else "tomorrow" if days == 1 else f"in {days} days")
    subject = f"Reminder: Your MHL appointment is {when}"
    body = (
        f"Dear {patient.get('name', '')},\n\n"
        f"This is a friendly reminder that your appointment at Micro Health Laboratories "
        f"is scheduled {when} ({patient['next_appointment']}).\n\n"
        f"Please bring:\n"
        f"  • A valid photo ID\n"
        f"  • Your MRN: {patient['patient_id']}\n"
        f"  • Any previous lab reports\n"
        f"  • A list of current medications\n\n"
        f"If you need to reschedule, please contact us at {config.MHL_PHONE}.\n\n"
        f"Best regards,\n{config.ORG_NAME}\n{config.MHL_WEBSITE}"
    )
    return subject, body


def send_reminder(patient: dict) -> tuple[bool, str]:
    """Send or log a reminder email for one patient. Returns (ok, detail)."""
    email = patient.get("email", "")
    subject, body = _compose(patient)
    detail = f"to={email} subject={subject!r}"
    if _smtp_enabled() and email:
        try:
            msg = MIMEText(body)
            msg["Subject"] = subject
            msg["From"] = SMTP_FROM
            msg["To"] = email
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as srv:
                srv.starttls()
                srv.login(SMTP_USER, SMTP_PASS)
                srv.sendmail(SMTP_FROM, [email], msg.as_string())
            db.log_audit("system", "reminder_sent", patient_id=patient["patient_id"], detail=detail)
            s3_logger.log_event("reminder_sent", email, patient_id=patient["patient_id"],
                                subject=subject)
            return True, f"Email sent to {email}"
        except Exception as e:
            db.log_audit("system", "reminder_failed", patient_id=patient["patient_id"],
                         detail=f"{detail} error={type(e).__name__}: {e}")
            return False, f"SMTP error: {type(e).__name__}: {e}"
    else:
        # Demo mode: record the attempt
        db.log_audit("system", "reminder_demo", patient_id=patient["patient_id"], detail=detail)
        s3_logger.log_event("reminder_demo", email or "no-email",
                            patient_id=patient["patient_id"], subject=subject, body=body)
        why = "no email on file" if not email else "SMTP not configured"
        return False, f"Logged only ({why}). Add SMTP env vars to actually send."


def send_all_due(days: int = 3) -> list[dict]:
    """Send reminders for every patient due within <days>. Returns per-patient result."""
    results = []
    for p in upcoming_appointments(days):
        ok, msg = send_reminder(p)
        results.append({"patient_id": p["patient_id"], "name": p.get("name", ""),
                        "days_away": p["days_away"], "ok": ok, "message": msg})
    return results
