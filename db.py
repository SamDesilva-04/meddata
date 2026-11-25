"""SQLite persistence — Sam's connection pattern + coworker's MRN/user/readings/chat API.

Tables: users, patients, readings, notes, chats, prescriptions, messages (doctor→patient secure inbox)
"""
from __future__ import annotations
import hashlib, hmac, secrets, sqlite3, uuid, pathlib
from datetime import datetime, date
import pandas as pd
import catalog, config

DB = pathlib.Path(__file__).parent / "meddata.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
    email TEXT PRIMARY KEY, name TEXT, role TEXT, patient_id TEXT DEFAULT '',
    pw TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS patients(
    patient_id TEXT PRIMARY KEY, age INTEGER, sex TEXT, glucose_status TEXT,
    next_appointment TEXT DEFAULT NULL, location TEXT DEFAULT NULL, created TEXT);
CREATE TABLE IF NOT EXISTS readings(
    id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id TEXT, biomarker TEXT,
    value REAL, unit TEXT, date TEXT, source TEXT DEFAULT 'manual', saved TEXT,
    UNIQUE(patient_id, biomarker, date));
CREATE TABLE IF NOT EXISTS notes(
    id INTEGER PRIMARY KEY AUTOINCREMENT, patient_id TEXT, author TEXT,
    text TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS chats(
    id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT, role TEXT, content TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS prescriptions(
    id TEXT PRIMARY KEY, patient_id TEXT, name TEXT, dose TEXT DEFAULT '',
    frequency TEXT DEFAULT '', duration TEXT DEFAULT '', instructions TEXT DEFAULT '',
    start TEXT, prescriber TEXT DEFAULT '', active INTEGER DEFAULT 1, created TEXT);
CREATE TABLE IF NOT EXISTS messages(
    id INTEGER PRIMARY KEY AUTOINCREMENT, from_name TEXT, from_role TEXT,
    to_patient TEXT, subject TEXT, body TEXT, is_read INTEGER DEFAULT 0, created TEXT);
"""


_conn_obj = None

def _conn():
    global _conn_obj
    if _conn_obj is None:
        _conn_obj = sqlite3.connect(str(DB), check_same_thread=False)
        _conn_obj.row_factory = sqlite3.Row
        _conn_obj.executescript(SCHEMA)
        _conn_obj.commit()
        # Migrations — safe to run on existing DBs
        for stmt in [
            "ALTER TABLE patients ADD COLUMN next_appointment TEXT DEFAULT NULL",
            "ALTER TABLE patients ADD COLUMN location TEXT DEFAULT NULL",
        ]:
            try:
                _conn_obj.execute(stmt); _conn_obj.commit()
            except sqlite3.OperationalError:
                pass
    return _conn_obj


def _rows(sql: str, params=()):
    return [dict(r) for r in _conn().execute(sql, params).fetchall()]


def _write(sql: str, params=()):
    c = _conn()
    cur = c.execute(sql, params)
    c.commit()
    return cur.lastrowid


def backend() -> str:
    return "SQLite"


def reconnect():
    global _conn_obj
    if _conn_obj:
        _conn_obj.close()
    _conn_obj = None


# ── password helpers ──────────────────────────────────────────
def _hash(pw: str, salt: str | None = None, iters: int = 200_000) -> str:
    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), iters).hex()
    return f"pbkdf2${iters}${salt}${h}"


def _check(pw: str, stored: str) -> bool:
    if len(stored) == 64 and "$" not in stored:
        return hmac.compare_digest(hashlib.sha256(pw.encode()).hexdigest(), stored)
    try:
        _, iters, salt, _h = stored.split("$")
        return hmac.compare_digest(_hash(pw, salt, int(iters)), stored)
    except Exception:
        return False


# ── users ──────────────────────────────────────────────────────
def create_user(email: str, password: str, name: str = "", role: str = "patient", patient_id: str = "") -> tuple[bool, str]:
    email = email.strip().lower()
    if "@" not in email:
        return False, "Enter a valid email address."
    if len(password) < 6:
        return False, "Password needs at least 6 characters."
    if role not in config.ROLES:
        role = "patient"
    if role in ("patient", "family") and not patient_id.strip():
        return False, "Patient and family accounts need a Patient ID (MRN)."
    if _rows("SELECT 1 FROM users WHERE email=?", (email,)):
        return False, "An account with this email already exists."
    _write("INSERT INTO users(email,name,role,patient_id,pw,created) VALUES(?,?,?,?,?,?)",
           (email, name.strip() or email.split("@")[0], role, patient_id.strip(),
            _hash(password), datetime.utcnow().isoformat()))
    if role == "patient" and patient_id.strip():
        upsert_patient(patient_id.strip())
    return True, "Account created."


def verify_user(email: str, password: str) -> dict | None:
    rows = _rows("SELECT * FROM users WHERE email=?", (email.strip().lower(),))
    if rows and _check(password, rows[0]["pw"]):
        u = {k: v for k, v in rows[0].items() if k != "pw"}
        return u
    return None


def list_users() -> list[dict]:
    return _rows("SELECT email,name,role,patient_id,created FROM users ORDER BY email")


def set_role(email: str, role: str):
    _write("UPDATE users SET role=? WHERE email=?", (role, email))


# ── patients ──────────────────────────────────────────────────
def upsert_patient(pid: str, **fields):
    if not _rows("SELECT 1 FROM patients WHERE patient_id=?", (pid,)):
        _write("INSERT INTO patients(patient_id,created) VALUES(?,?)", (pid, datetime.utcnow().isoformat()))
    for k, v in fields.items():
        if v not in (None, ""):
            _write(f"UPDATE patients SET {k}=? WHERE patient_id=?", (v, pid))


def get_patient(pid: str) -> dict:
    r = _rows("SELECT * FROM patients WHERE patient_id=?", (pid,))
    return r[0] if r else {"patient_id": pid}


def list_patients() -> list[dict]:
    return _rows("SELECT * FROM patients ORDER BY patient_id")


# ── readings ──────────────────────────────────────────────────
def save_readings(pid: str, rows: list[dict], source: str = "manual") -> int:
    upsert_patient(pid)
    n = 0
    for r in rows:
        name = catalog.canonical(r["biomarker"]) or r["biomarker"]
        d = pd.to_datetime(r["date"]).strftime("%Y-%m-%d")
        unit = r.get("unit") or catalog.info(name).get("unit", "")
        try:
            _write("INSERT INTO readings(patient_id,biomarker,value,unit,date,source,saved) VALUES(?,?,?,?,?,?,?)",
                   (pid, name, float(r["value"]), unit, d, source, datetime.utcnow().isoformat()))
        except sqlite3.IntegrityError:
            _write("UPDATE readings SET value=?,unit=?,source=?,saved=? WHERE patient_id=? AND biomarker=? AND date=?",
                   (float(r["value"]), unit, source, datetime.utcnow().isoformat(), pid, name, d))
        n += 1
    return n


def last_visit(pid: str):
    r = _rows("SELECT MAX(date) AS d FROM readings WHERE patient_id=?", (pid,))
    if r and r[0]["d"]:
        return pd.to_datetime(r[0]["d"])
    return None


def _build_df(raw: list[dict]) -> pd.DataFrame:
    if not raw:
        return pd.DataFrame(columns=["patient_id", "biomarker", "value", "unit", "date",
                                     "category", "ref_low", "ref_high", "state", "direction"])
    df = pd.DataFrame(raw)
    df = df.drop(columns=["id", "saved", "source"], errors="ignore")
    df["date"] = pd.to_datetime(df["date"])
    cat = catalog.catalogue()
    df["category"] = df["biomarker"].map(lambda b: cat.get(b, {}).get("category", "other"))
    df["ref_low"] = df["biomarker"].map(lambda b: cat.get(b, {}).get("reference_low"))
    df["ref_high"] = df["biomarker"].map(lambda b: cat.get(b, {}).get("reference_high"))
    sd = [catalog.classify(v, b) for v, b in zip(df["value"], df["biomarker"])]
    df["state"], df["direction"] = [s[0] for s in sd], [s[1] for s in sd]
    return df.sort_values(["patient_id", "biomarker", "date"]).reset_index(drop=True)


def history(pid: str) -> pd.DataFrame:
    return _build_df(_rows("SELECT * FROM readings WHERE patient_id=?", (pid,)))


def all_history() -> pd.DataFrame:
    return _build_df(_rows("SELECT * FROM readings"))


# ── notes ─────────────────────────────────────────────────────
def add_note(pid: str, author: str, text: str, audio: bytes | None = None):
    _write("INSERT INTO notes(patient_id,author,text,created) VALUES(?,?,?,?)",
           (pid, author, text.strip(), datetime.utcnow().isoformat()))


def list_notes(pid: str) -> list[dict]:
    rows = _rows("SELECT * FROM notes WHERE patient_id=? ORDER BY created DESC", (pid,))
    for r in rows:
        try:
            r["created"] = datetime.fromisoformat(r["created"])
        except Exception:
            pass
    return rows


# ── chat (AI conversation history) ───────────────────────────
def add_message(key: str, role: str, content: str):
    _write("INSERT INTO chats(key,role,content,created) VALUES(?,?,?,?)",
           (key, role, content, datetime.utcnow().isoformat()))


def get_messages(key: str) -> list[dict]:
    return _rows("SELECT role,content,created FROM chats WHERE key=? ORDER BY created", (key,))


def clear_messages(key: str):
    _conn().execute("DELETE FROM chats WHERE key=?", (key,))
    _conn().commit()


# ── prescriptions ─────────────────────────────────────────────
def add_prescription(pid: str, name: str, dose="", frequency="", duration="",
                     instructions="", start: date | None = None, prescriber="") -> bool:
    if not (pid and name.strip()):
        return False
    _write("INSERT INTO prescriptions(id,patient_id,name,dose,frequency,duration,instructions,start,prescriber,created) VALUES(?,?,?,?,?,?,?,?,?,?)",
           (uuid.uuid4().hex, pid, name.strip(), dose, frequency, duration, instructions,
            str(start or date.today()), prescriber, datetime.utcnow().isoformat()))
    return True


def get_prescriptions(pid: str) -> list[dict]:
    return _rows("SELECT * FROM prescriptions WHERE patient_id=? ORDER BY active DESC, created DESC", (pid,))


def set_prescription_active(mid: str, active: bool):
    _write("UPDATE prescriptions SET active=? WHERE id=?", (1 if active else 0, mid))


# ── secure doctor→patient messages ───────────────────────────
def send_message(from_name: str, from_role: str, to_patient: str, subject: str, body: str) -> int:
    return _write("INSERT INTO messages(from_name,from_role,to_patient,subject,body,created) VALUES(?,?,?,?,?,?)",
                  (from_name, from_role, to_patient, subject, body, datetime.utcnow().isoformat()))


def get_patient_inbox(patient_id: str) -> list[dict]:
    rows = _rows("SELECT * FROM messages WHERE to_patient=? ORDER BY created DESC", (patient_id,))
    for r in rows:
        try:
            r["created"] = datetime.fromisoformat(r["created"])
        except Exception:
            pass
    return rows


def get_doctor_sent(doctor_name: str) -> list[dict]:
    rows = _rows("SELECT * FROM messages WHERE from_name=? ORDER BY created DESC", (doctor_name,))
    for r in rows:
        try:
            r["created"] = datetime.fromisoformat(r["created"])
        except Exception:
            pass
    return rows


def mark_read(msg_id: int):
    _write("UPDATE messages SET is_read=1 WHERE id=?", (msg_id,))


def unread_count(patient_id: str) -> int:
    r = _rows("SELECT COUNT(*) AS n FROM messages WHERE to_patient=? AND is_read=0", (patient_id,))
    return r[0]["n"] if r else 0


# ── demo seed ─────────────────────────────────────────────────
def seed():
    """Seed demo patients — Ashwath (father/patient) + Adarsh (son/family) + doctor + admin."""
    if _rows("SELECT 1 FROM readings LIMIT 1"):
        return

    # ── accounts ──────────────────────────────────────────────
    # Ashwath Kumar — 60M diabetic father living in Kerala
    create_user("ashwath@mhl.test",      "demo1234", "Ashwath Kumar",   "patient",   "MRN1")
    # Adarsh Kumar — Ashwath's son monitoring from abroad (family role)
    create_user("adarsh@mhl.test",       "demo1234", "Adarsh Kumar",    "family",    "MRN1")
    create_user("demo.doctor@mhl.test",  "demo1234", "Dr. Priya Nair",  "clinician", "")
    create_user("admin@mhl.test",        "demo1234", "Admin",           "admin",     "")

    # ── MRN1 · Ashwath Kumar, 60M · T2D (worsening) — Adarsh's father ──
    upsert_patient("MRN1", age=60, sex="M", glucose_status="T2D", next_appointment="2026-12-20", location="Kochi, Kerala")
    save_readings("MRN1", [
        {"biomarker": "HbA1c",           "value": 6.2,  "unit": "%",             "date": "2026-03-01"},
        {"biomarker": "Fasting Glucose",  "value": 112,  "unit": "mg/dL",         "date": "2026-03-01"},
        {"biomarker": "LDL Cholesterol",  "value": 138,  "unit": "mg/dL",         "date": "2026-03-01"},
        {"biomarker": "HDL Cholesterol",  "value": 38,   "unit": "mg/dL",         "date": "2026-03-01"},
        {"biomarker": "Triglycerides",    "value": 195,  "unit": "mg/dL",         "date": "2026-03-01"},
        {"biomarker": "Creatinine",       "value": 1.1,  "unit": "mg/dL",         "date": "2026-03-01"},
        {"biomarker": "eGFR",             "value": 72,   "unit": "mL/min/1.73m²", "date": "2026-03-01"},
        {"biomarker": "Vitamin B12",      "value": 185,  "unit": "pg/mL",         "date": "2026-03-01"},
        {"biomarker": "HbA1c",           "value": 6.5,  "unit": "%",             "date": "2026-06-15"},
        {"biomarker": "Fasting Glucose",  "value": 126,  "unit": "mg/dL",         "date": "2026-06-15"},
        {"biomarker": "LDL Cholesterol",  "value": 142,  "unit": "mg/dL",         "date": "2026-06-15"},
        {"biomarker": "HDL Cholesterol",  "value": 36,   "unit": "mg/dL",         "date": "2026-06-15"},
        {"biomarker": "Triglycerides",    "value": 210,  "unit": "mg/dL",         "date": "2026-06-15"},
        {"biomarker": "Creatinine",       "value": 1.15, "unit": "mg/dL",         "date": "2026-06-15"},
        {"biomarker": "eGFR",             "value": 68,   "unit": "mL/min/1.73m²", "date": "2026-06-15"},
        {"biomarker": "HbA1c",           "value": 7.1,  "unit": "%",             "date": "2026-09-20"},
        {"biomarker": "Fasting Glucose",  "value": 148,  "unit": "mg/dL",         "date": "2026-09-20"},
        {"biomarker": "LDL Cholesterol",  "value": 128,  "unit": "mg/dL",         "date": "2026-09-20"},
        {"biomarker": "HDL Cholesterol",  "value": 40,   "unit": "mg/dL",         "date": "2026-09-20"},
        {"biomarker": "Triglycerides",    "value": 185,  "unit": "mg/dL",         "date": "2026-09-20"},
        {"biomarker": "Creatinine",       "value": 1.2,  "unit": "mg/dL",         "date": "2026-09-20"},
        {"biomarker": "eGFR",             "value": 65,   "unit": "mL/min/1.73m²", "date": "2026-09-20"},
        {"biomarker": "Vitamin B12",      "value": 210,  "unit": "pg/mL",         "date": "2026-09-20"},
    ], "demo")
    add_prescription("MRN1", "Metformin", "500mg", "Twice daily", "3 months",
                     "Take with meals. Monitor blood sugar weekly.", prescriber="Dr. Priya Nair")
    add_prescription("MRN1", "Atorvastatin", "10mg", "Once daily at night", "Ongoing",
                     "For cholesterol. Avoid grapefruit juice.", prescriber="Dr. Priya Nair")
    send_message("Dr. Priya Nair", "clinician", "MRN1",
                 "Your latest HbA1c results",
                 "Dear Ashwath,\n\nYour HbA1c has reached 7.1% — this now falls in the diabetes range. "
                 "Please come in for a full review. Continue Metformin and monitor your diet.\n\n"
                 "We will discuss lifestyle changes and consider adjusting your medication.\n\nDr. Priya Nair")

    # ── MRN2 · Leela Menon, 64F · Prediabetes, improving ─────
    upsert_patient("MRN2", age=64, sex="F", glucose_status="Prediabetes")
    save_readings("MRN2", [
        {"biomarker": "HbA1c",           "value": 6.4,  "unit": "%",             "date": "2026-01-10"},
        {"biomarker": "Fasting Glucose",  "value": 118,  "unit": "mg/dL",         "date": "2026-01-10"},
        {"biomarker": "LDL Cholesterol",  "value": 122,  "unit": "mg/dL",         "date": "2026-01-10"},
        {"biomarker": "HDL Cholesterol",  "value": 52,   "unit": "mg/dL",         "date": "2026-01-10"},
        {"biomarker": "Triglycerides",    "value": 158,  "unit": "mg/dL",         "date": "2026-01-10"},
        {"biomarker": "TSH",              "value": 5.8,  "unit": "mIU/L",         "date": "2026-01-10"},
        {"biomarker": "Vitamin D",        "value": 18,   "unit": "ng/mL",         "date": "2026-01-10"},
        {"biomarker": "Vitamin B12",      "value": 220,  "unit": "pg/mL",         "date": "2026-01-10"},
        {"biomarker": "HbA1c",           "value": 6.1,  "unit": "%",             "date": "2026-05-20"},
        {"biomarker": "Fasting Glucose",  "value": 108,  "unit": "mg/dL",         "date": "2026-05-20"},
        {"biomarker": "LDL Cholesterol",  "value": 110,  "unit": "mg/dL",         "date": "2026-05-20"},
        {"biomarker": "HDL Cholesterol",  "value": 55,   "unit": "mg/dL",         "date": "2026-05-20"},
        {"biomarker": "Triglycerides",    "value": 140,  "unit": "mg/dL",         "date": "2026-05-20"},
        {"biomarker": "TSH",              "value": 4.2,  "unit": "mIU/L",         "date": "2026-05-20"},
        {"biomarker": "Vitamin D",        "value": 28,   "unit": "ng/mL",         "date": "2026-05-20"},
        {"biomarker": "HbA1c",           "value": 5.9,  "unit": "%",             "date": "2026-10-05"},
        {"biomarker": "Fasting Glucose",  "value": 98,   "unit": "mg/dL",         "date": "2026-10-05"},
        {"biomarker": "LDL Cholesterol",  "value": 98,   "unit": "mg/dL",         "date": "2026-10-05"},
        {"biomarker": "HDL Cholesterol",  "value": 58,   "unit": "mg/dL",         "date": "2026-10-05"},
        {"biomarker": "Triglycerides",    "value": 128,  "unit": "mg/dL",         "date": "2026-10-05"},
        {"biomarker": "TSH",              "value": 3.1,  "unit": "mIU/L",         "date": "2026-10-05"},
        {"biomarker": "Vitamin D",        "value": 36,   "unit": "ng/mL",         "date": "2026-10-05"},
        {"biomarker": "Vitamin B12",      "value": 310,  "unit": "pg/mL",         "date": "2026-10-05"},
    ], "demo")
    add_prescription("MRN2", "Levothyroxine", "50mcg", "Once daily fasting", "Ongoing",
                     "Take 30 min before breakfast. Do not miss doses.", prescriber="Dr. Priya Nair")
    add_prescription("MRN2", "Vitamin D3", "60,000 IU", "Once weekly", "3 months",
                     "Take with a fatty meal for best absorption.", prescriber="Dr. Priya Nair")

    # ── MRN3 · Rajan Pillai, 70M · T2D + CKD (high risk) ─────
    upsert_patient("MRN3", age=70, sex="M", glucose_status="T2D")
    save_readings("MRN3", [
        {"biomarker": "HbA1c",           "value": 8.4,  "unit": "%",             "date": "2026-02-14"},
        {"biomarker": "Fasting Glucose",  "value": 182,  "unit": "mg/dL",         "date": "2026-02-14"},
        {"biomarker": "Creatinine",       "value": 1.9,  "unit": "mg/dL",         "date": "2026-02-14"},
        {"biomarker": "eGFR",             "value": 42,   "unit": "mL/min/1.73m²", "date": "2026-02-14"},
        {"biomarker": "BUN",              "value": 28,   "unit": "mg/dL",         "date": "2026-02-14"},
        {"biomarker": "LDL Cholesterol",  "value": 162,  "unit": "mg/dL",         "date": "2026-02-14"},
        {"biomarker": "HDL Cholesterol",  "value": 32,   "unit": "mg/dL",         "date": "2026-02-14"},
        {"biomarker": "Triglycerides",    "value": 245,  "unit": "mg/dL",         "date": "2026-02-14"},
        {"biomarker": "Hemoglobin",       "value": 10.2, "unit": "g/dL",          "date": "2026-02-14"},
        {"biomarker": "Vitamin B12",      "value": 148,  "unit": "pg/mL",         "date": "2026-02-14"},
        {"biomarker": "HbA1c",           "value": 8.9,  "unit": "%",             "date": "2026-07-10"},
        {"biomarker": "Fasting Glucose",  "value": 196,  "unit": "mg/dL",         "date": "2026-07-10"},
        {"biomarker": "Creatinine",       "value": 2.1,  "unit": "mg/dL",         "date": "2026-07-10"},
        {"biomarker": "eGFR",             "value": 36,   "unit": "mL/min/1.73m²", "date": "2026-07-10"},
        {"biomarker": "BUN",              "value": 34,   "unit": "mg/dL",         "date": "2026-07-10"},
        {"biomarker": "LDL Cholesterol",  "value": 170,  "unit": "mg/dL",         "date": "2026-07-10"},
        {"biomarker": "HDL Cholesterol",  "value": 30,   "unit": "mg/dL",         "date": "2026-07-10"},
        {"biomarker": "Triglycerides",    "value": 268,  "unit": "mg/dL",         "date": "2026-07-10"},
        {"biomarker": "Hemoglobin",       "value": 9.8,  "unit": "g/dL",          "date": "2026-07-10"},
    ], "demo")
    add_prescription("MRN3", "Insulin Glargine", "20 units", "Once at bedtime", "Ongoing",
                     "Inject subcutaneously. Rotate sites.", prescriber="Dr. Priya Nair")
    add_prescription("MRN3", "Amlodipine", "5mg", "Once daily", "Ongoing",
                     "For blood pressure. Report any ankle swelling.", prescriber="Dr. Priya Nair")
    send_message("Dr. Priya Nair", "clinician", "MRN3",
                 "Urgent: Kidney function declining",
                 "Dear Rajan,\n\nYour eGFR has dropped to 36 — your kidneys need urgent attention. "
                 "Please avoid NSAIDs (ibuprofen, diclofenac) and get a nephrology referral this week.\n\n"
                 "Also please bring someone with you to your next appointment.\n\nDr. Priya Nair")

    # ── MRN4 · Sunitha George, 45F · Normal / Low risk ────────
    upsert_patient("MRN4", age=45, sex="F", glucose_status="Normal")
    save_readings("MRN4", [
        {"biomarker": "HbA1c",           "value": 5.2,  "unit": "%",             "date": "2026-04-08"},
        {"biomarker": "Fasting Glucose",  "value": 88,   "unit": "mg/dL",         "date": "2026-04-08"},
        {"biomarker": "LDL Cholesterol",  "value": 92,   "unit": "mg/dL",         "date": "2026-04-08"},
        {"biomarker": "HDL Cholesterol",  "value": 68,   "unit": "mg/dL",         "date": "2026-04-08"},
        {"biomarker": "Triglycerides",    "value": 95,   "unit": "mg/dL",         "date": "2026-04-08"},
        {"biomarker": "TSH",              "value": 2.4,  "unit": "mIU/L",         "date": "2026-04-08"},
        {"biomarker": "Vitamin D",        "value": 42,   "unit": "ng/mL",         "date": "2026-04-08"},
        {"biomarker": "Hemoglobin",       "value": 12.8, "unit": "g/dL",          "date": "2026-04-08"},
        {"biomarker": "Creatinine",       "value": 0.8,  "unit": "mg/dL",         "date": "2026-04-08"},
        {"biomarker": "eGFR",             "value": 92,   "unit": "mL/min/1.73m²", "date": "2026-04-08"},
        {"biomarker": "HbA1c",           "value": 5.1,  "unit": "%",             "date": "2026-10-15"},
        {"biomarker": "Fasting Glucose",  "value": 85,   "unit": "mg/dL",         "date": "2026-10-15"},
        {"biomarker": "LDL Cholesterol",  "value": 88,   "unit": "mg/dL",         "date": "2026-10-15"},
        {"biomarker": "HDL Cholesterol",  "value": 72,   "unit": "mg/dL",         "date": "2026-10-15"},
        {"biomarker": "Triglycerides",    "value": 88,   "unit": "mg/dL",         "date": "2026-10-15"},
        {"biomarker": "Hemoglobin",       "value": 13.2, "unit": "g/dL",          "date": "2026-10-15"},
        {"biomarker": "Creatinine",       "value": 0.78, "unit": "mg/dL",         "date": "2026-10-15"},
        {"biomarker": "eGFR",             "value": 95,   "unit": "mL/min/1.73m²", "date": "2026-10-15"},
    ], "demo")

    # ── MRN5 · Biju Thomas, 58M · Cardiac risk + fatty liver ──
    upsert_patient("MRN5", age=58, sex="M", glucose_status="Prediabetes")
    save_readings("MRN5", [
        {"biomarker": "HbA1c",           "value": 6.0,  "unit": "%",             "date": "2026-02-01"},
        {"biomarker": "Fasting Glucose",  "value": 108,  "unit": "mg/dL",         "date": "2026-02-01"},
        {"biomarker": "LDL Cholesterol",  "value": 178,  "unit": "mg/dL",         "date": "2026-02-01"},
        {"biomarker": "HDL Cholesterol",  "value": 34,   "unit": "mg/dL",         "date": "2026-02-01"},
        {"biomarker": "Triglycerides",    "value": 310,  "unit": "mg/dL",         "date": "2026-02-01"},
        {"biomarker": "Total Cholesterol","value": 258,  "unit": "mg/dL",         "date": "2026-02-01"},
        {"biomarker": "ALT",              "value": 68,   "unit": "U/L",           "date": "2026-02-01"},
        {"biomarker": "AST",              "value": 52,   "unit": "U/L",           "date": "2026-02-01"},
        {"biomarker": "GGT",              "value": 82,   "unit": "U/L",           "date": "2026-02-01"},
        {"biomarker": "Uric Acid",        "value": 7.8,  "unit": "mg/dL",         "date": "2026-02-01"},
        {"biomarker": "LDL Cholesterol",  "value": 165,  "unit": "mg/dL",         "date": "2026-07-22"},
        {"biomarker": "HDL Cholesterol",  "value": 36,   "unit": "mg/dL",         "date": "2026-07-22"},
        {"biomarker": "Triglycerides",    "value": 285,  "unit": "mg/dL",         "date": "2026-07-22"},
        {"biomarker": "Total Cholesterol","value": 242,  "unit": "mg/dL",         "date": "2026-07-22"},
        {"biomarker": "ALT",              "value": 74,   "unit": "U/L",           "date": "2026-07-22"},
        {"biomarker": "AST",              "value": 58,   "unit": "U/L",           "date": "2026-07-22"},
        {"biomarker": "HbA1c",           "value": 6.2,  "unit": "%",             "date": "2026-07-22"},
        {"biomarker": "Fasting Glucose",  "value": 115,  "unit": "mg/dL",         "date": "2026-07-22"},
        {"biomarker": "Uric Acid",        "value": 8.2,  "unit": "mg/dL",         "date": "2026-07-22"},
    ], "demo")
    add_prescription("MRN5", "Rosuvastatin", "20mg", "Once daily at night", "Ongoing",
                     "High-intensity statin for cardiac risk. Check LFT in 3 months.", prescriber="Dr. Priya Nair")
    send_message("Dr. Priya Nair", "clinician", "MRN5",
                 "Cholesterol and liver results — action needed",
                 "Dear Biju,\n\nYour LDL is significantly elevated and your liver enzymes (ALT/AST) are "
                 "above normal — this may indicate fatty liver related to your lipid levels.\n\n"
                 "Please reduce alcohol, avoid fried foods, and walk 30 minutes daily. "
                 "Come in within 2 weeks for a review.\n\nDr. Priya Nair")

    # ── MRN6 · Anitha Ravi, 38F · Anaemia + B12 deficiency ───
    upsert_patient("MRN6", age=38, sex="F", glucose_status="Normal")
    save_readings("MRN6", [
        {"biomarker": "Hemoglobin",       "value": 9.4,  "unit": "g/dL",          "date": "2026-03-18"},
        {"biomarker": "Hematocrit",       "value": 29,   "unit": "%",             "date": "2026-03-18"},
        {"biomarker": "RBC Count",        "value": 3.2,  "unit": "million/µL",    "date": "2026-03-18"},
        {"biomarker": "MCV",              "value": 72,   "unit": "fL",            "date": "2026-03-18"},
        {"biomarker": "Serum Iron",       "value": 38,   "unit": "µg/dL",         "date": "2026-03-18"},
        {"biomarker": "Ferritin",         "value": 6,    "unit": "ng/mL",         "date": "2026-03-18"},
        {"biomarker": "TIBC",             "value": 420,  "unit": "µg/dL",         "date": "2026-03-18"},
        {"biomarker": "Vitamin B12",      "value": 142,  "unit": "pg/mL",         "date": "2026-03-18"},
        {"biomarker": "Folate",           "value": 3.1,  "unit": "ng/mL",         "date": "2026-03-18"},
        {"biomarker": "HbA1c",           "value": 5.0,  "unit": "%",             "date": "2026-03-18"},
        {"biomarker": "Hemoglobin",       "value": 10.8, "unit": "g/dL",          "date": "2026-07-05"},
        {"biomarker": "Hematocrit",       "value": 33,   "unit": "%",             "date": "2026-07-05"},
        {"biomarker": "Serum Iron",       "value": 58,   "unit": "µg/dL",         "date": "2026-07-05"},
        {"biomarker": "Ferritin",         "value": 14,   "unit": "ng/mL",         "date": "2026-07-05"},
        {"biomarker": "Vitamin B12",      "value": 198,  "unit": "pg/mL",         "date": "2026-07-05"},
        {"biomarker": "Folate",           "value": 5.2,  "unit": "ng/mL",         "date": "2026-07-05"},
        {"biomarker": "Hemoglobin",       "value": 11.9, "unit": "g/dL",          "date": "2026-11-01"},
        {"biomarker": "Ferritin",         "value": 22,   "unit": "ng/mL",         "date": "2026-11-01"},
        {"biomarker": "Vitamin B12",      "value": 265,  "unit": "pg/mL",         "date": "2026-11-01"},
        {"biomarker": "Folate",           "value": 7.8,  "unit": "ng/mL",         "date": "2026-11-01"},
    ], "demo")
    add_prescription("MRN6", "Ferrous Sulphate", "200mg", "Twice daily", "3 months",
                     "Take on empty stomach with vitamin C. May cause dark stools.", prescriber="Dr. Priya Nair")
    add_prescription("MRN6", "Methylcobalamin (B12)", "1500mcg", "Once daily", "2 months",
                     "Sublingual tablet — dissolve under tongue.", prescriber="Dr. Priya Nair")
