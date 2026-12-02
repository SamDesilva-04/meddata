"""S3 event logger — writes login/logout and critical events as JSON to S3.

Bucket layout:
    mhl-meddata-storage/
        events/YYYY-MM-DD/HHMMSS-<action>-<user>.json
        uploads/<patient_id>/<timestamp>-<filename>
        backups/YYYY-MM-DD-nightly.sql

Falls back silently if S3 isn't reachable — never crashes the app.
"""
from __future__ import annotations
import json, os
from datetime import datetime

BUCKET = os.getenv("S3_BUCKET", "mhl-meddata-storage")
REGION = os.getenv("AWS_REGION", "us-east-1")

_client = None
_enabled = True


def _s3():
    global _client, _enabled
    if _client is None and _enabled:
        try:
            import boto3
            _client = boto3.client("s3", region_name=REGION)
        except Exception:
            _enabled = False
    return _client


def log_event(action: str, user_email: str, **extra):
    """Write a login/logout/view event to S3 as a timestamped JSON file."""
    if not _enabled:
        return
    client = _s3()
    if client is None:
        return
    now = datetime.utcnow()
    day = now.strftime("%Y-%m-%d")
    stamp = now.strftime("%H%M%S")
    safe_user = user_email.replace("@", "_at_").replace("/", "_")
    key = f"events/{day}/{stamp}-{action}-{safe_user}.json"
    body = json.dumps({
        "timestamp": now.isoformat(),
        "action": action,
        "user": user_email,
        **extra,
    }, indent=2)
    try:
        client.put_object(Bucket=BUCKET, Key=key, Body=body.encode(), ContentType="application/json")
    except Exception:
        pass  # Silent fail — never block the app


def upload_file(patient_id: str, filename: str, data: bytes, content_type: str = "application/pdf") -> str | None:
    """Store a patient-uploaded PDF in S3 and return the S3 key."""
    if not _enabled:
        return None
    client = _s3()
    if client is None:
        return None
    stamp = datetime.utcnow().strftime("%Y-%m-%d-%H%M%S")
    safe_name = filename.replace("/", "_").replace("\\", "_")
    key = f"uploads/{patient_id}/{stamp}-{safe_name}"
    try:
        client.put_object(Bucket=BUCKET, Key=key, Body=data, ContentType=content_type)
        return key
    except Exception:
        return None


def enabled() -> bool:
    _s3()
    return _enabled
