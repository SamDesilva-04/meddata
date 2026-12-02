"""Flask REST API server for MHL MEDDATA.
Serves login_prototype.html and exposes real data via /api/* endpoints.
Run: python server.py  (port 8502)
"""
from __future__ import annotations
import sys, os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from flask import Flask, request, jsonify, send_file, session
import io, json, datetime, threading, pandas as pd

import db, agents, analytics, config

app = Flask(__name__, static_folder=BASE_DIR, static_url_path='')
app.secret_key = os.environ.get('MHL_SECRET', 'mhl_meddata_secret_2026')

# ── S3 analytics (optional — only active when MHL_S3_BUCKET env var is set) ──
_S3_BUCKET = os.environ.get('MHL_S3_BUCKET', '')

def _log_to_s3(event: dict):
    """Fire-and-forget: append a JSON event line to S3."""
    if not _S3_BUCKET:
        return
    def _push():
        try:
            import boto3
            s3 = boto3.client('s3')
            key = f"analytics/{datetime.date.today().isoformat()}.jsonl"
            line = json.dumps(event) + '\n'
            # Append by fetching existing object first
            try:
                old = s3.get_object(Bucket=_S3_BUCKET, Key=key)['Body'].read().decode()
            except s3.exceptions.NoSuchKey:
                old = ''
            except Exception:
                old = ''
            s3.put_object(Bucket=_S3_BUCKET, Key=key,
                          Body=(old + line).encode(),
                          ContentType='application/x-ndjson')
        except Exception as exc:
            print(f'[S3 analytics] {exc}', flush=True)
    threading.Thread(target=_push, daemon=True).start()

if config.DEMO_SEED:
    db.seed()


# ── helpers ──────────────────────────────────────────────────────────────────

def _require_login():
    """Return (user_dict, None) or (None, 401_response)."""
    u = session.get('user')
    if not u:
        return None, (jsonify({'error': 'Not authenticated'}), 401)
    return u, None


def _pid(user: dict) -> str | None:
    return user.get('patient_id') or None


def _initials(name: str) -> str:
    parts = (name or '').split()
    return (''.join(p[0] for p in parts[:2])).upper() or '??'


def _rel_time(dt_str: str) -> str:
    """Convert ISO timestamp to relative string."""
    from datetime import datetime, timezone
    try:
        dt = datetime.fromisoformat(str(dt_str))
        now = datetime.utcnow()
        diff = int((now - dt).total_seconds())
        if diff < 60: return 'Just now'
        if diff < 3600: return f'{diff // 60}m ago'
        if diff < 86400: return f'{diff // 3600}h ago'
        return f'{diff // 86400}d ago'
    except Exception:
        return str(dt_str)[:10]


# ── static ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return send_file(os.path.join(BASE_DIR, 'login_prototype.html'))


# ── auth ──────────────────────────────────────────────────────────────────────

def _client_ip():
    # X-Forwarded-For may contain a list; take the first (the real client)
    xff = request.headers.get('X-Forwarded-For', '')
    if xff:
        return xff.split(',')[0].strip()
    return request.remote_addr or ''


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json(force=True) or {}
    email = data.get('email', '').strip()
    password = data.get('password', '')
    ip = _client_ip()
    ua = request.headers.get('User-Agent', '')[:300]
    user = db.verify_user(email, password)
    if not user:
        if hasattr(db, 'log_audit'):
            db.log_audit(email, 'login_failed', ip=ip, user_agent=ua)
        return jsonify({'error': 'Invalid email or password'}), 401
    # Normalize role: db stores 'patient','family','clinician','admin'
    # HTML uses 'patient','family','doctor','admin'
    role_map = {'clinician': 'doctor'}
    user['ui_role'] = role_map.get(user['role'], user['role'])
    session['user'] = user
    if hasattr(db, 'log_audit'):
        db.log_audit(email, 'login', user.get('patient_id', ''),
                     ip=ip, user_agent=ua, detail=f"role={user.get('role','')}")
    _log_to_s3({
        'event': 'login',
        'email': email,
        'role': user.get('role'),
        'ip': ip,
        'ua': ua[:200],
        'ts': datetime.datetime.utcnow().isoformat(),
    })
    return jsonify({'user': user})


@app.route('/api/auth/logout', methods=['POST'])
def logout():
    u = session.get('user') or {}
    if hasattr(db, 'log_audit'):
        db.log_audit(u.get('email', ''), 'logout', u.get('patient_id', ''),
                     ip=_client_ip(), user_agent=request.headers.get('User-Agent', '')[:300])
    session.clear()
    return jsonify({})


@app.route('/api/me')
def me():
    u, err = _require_login()
    if err: return err
    return jsonify({'user': u})


# ── signup ────────────────────────────────────────────────────────────────────

@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.get_json(force=True) or {}
    name  = data.get('name', '')
    email = data.get('email', '')
    pw    = data.get('password', '')
    pid   = data.get('patient_id', '')
    ok, msg = db.create_user(email, pw, name=name, role='patient', patient_id=pid)
    if not ok:
        return jsonify({'ok': False, 'message': msg}), 400
    return jsonify({'ok': True, 'message': msg, 'pid': pid})


# ── patient endpoints ─────────────────────────────────────────────────────────

@app.route('/api/patient/summary')
def patient_summary():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify({'error': 'No patient ID on this account'}), 400

    df = db.history(pid)
    if df.empty:
        return jsonify({'score': 0, 'risk': 'LOW', 'kpis': {}, 'alerts': [],
                        'readings_count': 0, 'next_visit': None})

    rows = analytics.panel_summary(df)
    score = analytics.health_score(rows)
    risk  = analytics.overall_risk(rows)
    alert_list = analytics.alerts(rows)

    patient = db.get_patient(pid)
    next_visit = patient.get('next_appointment')

    # Build KPIs: abnormal count, latest HbA1c, active meds
    abnormal = [r for r in rows if r['state'] in ('abnormal', 'critical')]
    meds = db.get_prescriptions(pid)
    active_meds = [m for m in meds if m.get('active', 1)]

    kpis = {
        'abnormal_count': len(abnormal),
        'abnormal_names': [r['biomarker'] for r in abnormal[:3]],
        'active_meds': len(active_meds),
        'med_names': [m['name'] for m in active_meds[:3]],
    }

    return jsonify({
        'score': score,
        'risk': risk,
        'kpis': kpis,
        'alerts': alert_list,
        'readings_count': len(df),
        'next_visit': next_visit,
    })


@app.route('/api/patient/readings')
def patient_readings():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify([])

    df = db.history(pid)
    if df.empty:
        return jsonify([])

    rows = analytics.panel_summary(df)
    out = []
    for r in rows:
        # time-series for Chart.js
        dates  = [d.strftime('%Y-%m-%d') if hasattr(d, 'strftime') else str(d)[:10] for d in r['dates']]
        values = [v for v in r['values']]
        out.append({
            'marker':   r['biomarker'],
            'value':    r['latest'],
            'previous': r['previous'],
            'unit':     r['unit'],
            'state':    r['state'],
            'trend':    r['trend'],
            'change_pct': round(r['change_pct'], 1),
            'ref_lo':   r['ref_low'],
            'ref_hi':   r['ref_high'],
            'category': r['category'],
            'risk':     r['risk'],
            'date':     dates[-1] if dates else None,
            'series':   {'labels': dates, 'data': values},
        })
    return jsonify(out)


@app.route('/api/patient/messages')
def patient_messages():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify([])

    inbox = db.get_patient_inbox(pid)
    out = []
    for m in inbox:
        out.append({
            'id':              m['id'],
            'from':            m['from_name'],
            'from_role':       m['from_role'],
            'subject':         m.get('subject', ''),
            'preview':         (m.get('body', '') or '')[:120],
            'time':            _rel_time(m.get('created', '')),
            'unread':          not bool(m.get('is_read', 0)),
            'avatar_initials': _initials(m['from_name']),
        })
    return jsonify(out)


@app.route('/api/patient/medicines')
def patient_medicines():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify([])

    meds = db.get_prescriptions(pid)
    out = [{
        'name':       m['name'],
        'dose':       m.get('dose', ''),
        'freq':       m.get('frequency', ''),
        'notes':      m.get('instructions', ''),
        'prescriber': m.get('prescriber', ''),
        'active':     bool(m.get('active', 1)),
    } for m in meds if m.get('active', 1)]
    return jsonify(out)


@app.route('/api/patient/sos', methods=['POST'])
def patient_sos():
    u, err = _require_login()
    if err: return err
    # Placeholder SOS — log audit event
    if hasattr(db, 'log_audit'):
        db.log_audit(u.get('email', ''), 'sos_triggered', _pid(u) or '')
    return jsonify({'ok': True})


# ── AI endpoints ──────────────────────────────────────────────────────────────

@app.route('/api/ai/summary')
def ai_summary():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify({'text': 'No patient data linked to this account.'})

    lang = request.args.get('lang', 'en')
    audience = 'patient' if u.get('role') in ('patient', 'family') else 'clinician'

    df = db.history(pid)
    if df.empty:
        return jsonify({'text': 'No readings on file yet.'})

    rows = analytics.panel_summary(df)
    try:
        text = agents.analyse(rows, audience=audience, lang=lang)
    except Exception as e:
        text = f'AI unavailable: {e}'
    return jsonify({'text': text})


@app.route('/api/ai/chat', methods=['POST'])
def ai_chat():
    u, err = _require_login()
    if err: return err

    data = request.get_json(force=True) or {}
    messages = data.get('messages', [])  # [{role, content}, ...]
    pid = data.get('pid') or _pid(u)
    lang = data.get('lang', 'en')

    if not pid:
        return jsonify({'reply': 'No patient data linked to this account.'})

    df = db.history(pid)
    rows = analytics.panel_summary(df) if not df.empty else []

    # Last user message is the prompt
    prompt = ''
    history = []
    for m in messages:
        if m.get('role') == 'user':
            prompt = m.get('content', '')
        else:
            history.append(m)

    try:
        reply = agents.chat(prompt, rows, history, lang=lang)
    except Exception as e:
        reply = f'AI unavailable: {e}'
    return jsonify({'reply': reply})


# ── clinician endpoints ───────────────────────────────────────────────────────

@app.route('/api/clinician/cohort')
def clinician_cohort():
    u, err = _require_login()
    if err: return err
    if u.get('role') not in ('clinician', 'admin'):
        return jsonify({'error': 'Forbidden'}), 403

    all_df = db.all_history()
    patients = db.list_patients()
    users = db.list_users()
    # Build patient_id → name map from users
    pid_to_name = {}
    for usr in users:
        if usr.get('patient_id'):
            pid_to_name[usr['patient_id']] = usr.get('name', usr['patient_id'])

    out = []
    for p in patients:
        pid = p['patient_id']
        pdf = all_df[all_df['patient_id'] == pid] if not all_df.empty else pd.DataFrame()
        if pdf.empty:
            continue
        rows = analytics.panel_summary(pdf)
        score = analytics.health_score(rows)
        risk  = analytics.overall_risk(rows)
        # top abnormal markers
        bad_markers = [r['biomarker'] for r in rows if r['state'] in ('abnormal', 'critical')][:4]
        out.append({
            'pid':   pid,
            'name':  pid_to_name.get(pid, pid),
            'age':   p.get('age', '—'),
            'sex':   p.get('sex', '—'),
            'risk':  risk,
            'score': score,
            'markers': bad_markers,
            'glucose_status': p.get('glucose_status', ''),
        })
    # Sort by risk (HIGH first)
    risk_order = {'HIGH': 0, 'MEDIUM': 1, 'LOW': 2}
    out.sort(key=lambda x: risk_order.get(x['risk'], 3))
    return jsonify(out)


@app.route('/api/clinician/messages')
def clinician_messages():
    u, err = _require_login()
    if err: return err
    if u.get('role') not in ('clinician', 'admin'):
        return jsonify({'error': 'Forbidden'}), 403

    # Return messages this clinician sent (sent box) — no patient-to-doctor yet
    sent = db.get_doctor_sent(u.get('name', ''))
    out = [{
        'from':     m['to_patient'],
        'subject':  m.get('subject', ''),
        'preview':  (m.get('body', '') or '')[:100],
        'time':     _rel_time(m.get('created', '')),
        'unread':   False,
    } for m in sent]
    return jsonify(out)


# ── admin endpoints ───────────────────────────────────────────────────────────

@app.route('/api/admin/users')
def admin_users():
    u, err = _require_login()
    if err: return err
    if u.get('role') != 'admin':
        return jsonify({'error': 'Forbidden'}), 403
    users = db.list_users()
    return jsonify(users)


@app.route('/api/admin/audit')
def admin_audit():
    u, err = _require_login()
    if err: return err
    if u.get('role') != 'admin':
        return jsonify({'error': 'Forbidden'}), 403
    # db.log_audit / audit table may not exist — return empty gracefully
    try:
        rows = db._rows("SELECT * FROM audit ORDER BY ts DESC LIMIT 100")
        return jsonify(rows)
    except Exception:
        return jsonify([])


# ── patient: send message ─────────────────────────────────────────────────────

@app.route('/api/patient/send-message', methods=['POST'])
def patient_send_message():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify({'ok': False, 'error': 'No patient ID'}), 400
    data = request.get_json(force=True) or {}
    subject = data.get('subject', '').strip()
    body    = data.get('body', '').strip()
    if not body:
        return jsonify({'ok': False, 'error': 'Message body required'}), 400
    db.send_message(u.get('name', u.get('email', '')), u.get('role', 'patient'), pid, subject, body)
    return jsonify({'ok': True})


# ── patient: notes ────────────────────────────────────────────────────────────

@app.route('/api/patient/notes', methods=['GET', 'POST'])
def patient_notes():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify({'error': 'No patient ID'}), 400
    if request.method == 'GET':
        notes = db.list_notes(pid)
        for n in notes:
            if hasattr(n.get('created'), 'isoformat'):
                n['created'] = n['created'].isoformat()
        return jsonify(notes)
    data = request.get_json(force=True) or {}
    text = data.get('text', '').strip()
    if not text:
        return jsonify({'ok': False, 'error': 'Note text required'}), 400
    db.add_note(pid, u.get('name', u.get('email', '')), text)
    return jsonify({'ok': True})


# ── patient: pdf report ───────────────────────────────────────────────────────

@app.route('/api/patient/pdf-report')
def patient_pdf_report():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify({'error': 'No patient ID'}), 400
    df = db.history(pid)
    if df.empty:
        return jsonify({'error': 'No readings on file'}), 404
    rows = analytics.panel_summary(df)
    try:
        import report as rpt
        ai_text = ''
        try:
            ai_text = agents.analyse(rows, audience='patient', lang='en')
        except Exception:
            pass
        pdf_bytes = rpt.build_pdf(pid, rows, ai_text=ai_text)
    except Exception as e:
        return jsonify({'error': f'PDF generation failed: {e}'}), 500
    if hasattr(db, 'log_audit'):
        db.log_audit(u.get('email', ''), 'pdf_download', pid)
    return send_file(io.BytesIO(pdf_bytes), mimetype='application/pdf',
                     as_attachment=True, download_name=f'MHL_Report_{pid}.pdf')


# ── patient: upload ───────────────────────────────────────────────────────────

@app.route('/api/patient/upload', methods=['POST'])
def patient_upload():
    u, err = _require_login()
    if err: return err
    pid = _pid(u)
    if not pid:
        return jsonify({'ok': False, 'error': 'No patient ID'}), 400
    f = request.files.get('file')
    if not f:
        return jsonify({'ok': False, 'error': 'No file uploaded'}), 400
    data = f.read()
    name = f.filename or ''
    try:
        import ingest
        rows, date_found, source = ingest.from_pdf(data, name)
        if rows:
            import datetime
            date_str = date_found.strftime('%Y-%m-%d') if date_found else datetime.date.today().isoformat()
            for r in rows:
                r['date'] = date_str
            db.save_readings(pid, rows, source='upload')
            return jsonify({'ok': True, 'rows': rows, 'date': date_str})
        # Try plain text
        text = data.decode('utf-8', errors='ignore')
        rows = ingest.parse_text(text)
        if rows:
            import datetime
            date_str = (ingest.find_date(text) or datetime.date.today()).strftime('%Y-%m-%d') if hasattr(ingest.find_date(text) or datetime.date.today(), 'strftime') else datetime.date.today().isoformat()
            for r in rows:
                r['date'] = date_str
            db.save_readings(pid, rows, source='upload')
            return jsonify({'ok': True, 'rows': rows, 'date': date_str})
        return jsonify({'ok': False, 'error': 'No biomarker data found in file'}), 422
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500


# ── family: summary ───────────────────────────────────────────────────────────

@app.route('/api/family/summary')
def family_summary():
    u, err = _require_login()
    if err: return err
    pid = request.args.get('pid') or _pid(u)
    if not pid:
        return jsonify({'error': 'No patient ID'}), 400
    df = db.history(pid)
    if df.empty:
        return jsonify({'score': 0, 'risk': 'LOW', 'kpis': {}, 'alerts': [], 'readings_count': 0, 'next_visit': None})
    rows = analytics.panel_summary(df)
    score = analytics.health_score(rows)
    risk  = analytics.overall_risk(rows)
    alert_list = analytics.alerts(rows)
    patient = db.get_patient(pid)
    next_visit = patient.get('next_appointment')
    meds = db.get_prescriptions(pid)
    active_meds = [m for m in meds if m.get('active', 1)]
    kpis = {
        'abnormal_count': len([r for r in rows if r['state'] in ('abnormal', 'critical')]),
        'abnormal_names': [r['biomarker'] for r in rows if r['state'] in ('abnormal', 'critical')][:3],
        'active_meds': len(active_meds),
        'med_names': [m['name'] for m in active_meds[:3]],
    }
    return jsonify({'score': score, 'risk': risk, 'kpis': kpis, 'alerts': alert_list,
                    'readings_count': len(df), 'next_visit': next_visit})


# ── clinician: patient 360 ────────────────────────────────────────────────────

@app.route('/api/clinician/patient/<pid>')
def clinician_patient360(pid):
    u, err = _require_login()
    if err: return err
    if u.get('role') not in ('clinician', 'admin'):
        return jsonify({'error': 'Forbidden'}), 403
    df = db.history(pid)
    patient = db.get_patient(pid)
    rows = analytics.panel_summary(df) if not df.empty else []
    score = analytics.health_score(rows) if rows else 0
    risk  = analytics.overall_risk(rows) if rows else 'LOW'
    prescriptions = db.get_prescriptions(pid)
    notes = db.list_notes(pid)
    for n in notes:
        if hasattr(n.get('created'), 'isoformat'):
            n['created'] = n['created'].isoformat()
    # Build readings list
    readings = []
    for r in rows:
        dates  = [d.strftime('%Y-%m-%d') if hasattr(d, 'strftime') else str(d)[:10] for d in r['dates']]
        values = list(r['values'])
        readings.append({
            'marker': r['biomarker'], 'value': r['latest'], 'previous': r['previous'],
            'unit': r['unit'], 'state': r['state'], 'trend': r['trend'],
            'change_pct': round(r['change_pct'], 1), 'ref_lo': r['ref_low'],
            'ref_hi': r['ref_high'], 'category': r['category'], 'risk': r['risk'],
            'date': dates[-1] if dates else None, 'series': {'labels': dates, 'data': values},
        })
    # Get patient name from users
    users = db.list_users()
    name = next((usr.get('name', pid) for usr in users if usr.get('patient_id') == pid), pid)
    return jsonify({
        'pid': pid, 'name': name, 'patient': patient,
        'score': score, 'risk': risk,
        'readings': readings, 'prescriptions': prescriptions, 'notes': notes,
    })


# ── clinician: send message ───────────────────────────────────────────────────

@app.route('/api/clinician/send-message', methods=['POST'])
def clinician_send_message():
    u, err = _require_login()
    if err: return err
    if u.get('role') not in ('clinician', 'admin'):
        return jsonify({'error': 'Forbidden'}), 403
    data = request.get_json(force=True) or {}
    to_pid   = data.get('to_patient_id', '').strip()
    subject  = data.get('subject', '').strip()
    body     = data.get('body', '').strip()
    if not (to_pid and body):
        return jsonify({'ok': False, 'error': 'to_patient_id and body required'}), 400
    db.send_message(u.get('name', u.get('email', '')), u.get('role', 'clinician'), to_pid, subject, body)
    return jsonify({'ok': True})


# ── clinician: patients list ──────────────────────────────────────────────────

@app.route('/api/clinician/patients-list')
def clinician_patients_list():
    u, err = _require_login()
    if err: return err
    if u.get('role') not in ('clinician', 'admin'):
        return jsonify({'error': 'Forbidden'}), 403
    patients = db.list_patients()
    users = db.list_users()
    pid_to_name = {usr['patient_id']: usr.get('name', usr['patient_id'])
                   for usr in users if usr.get('patient_id')}
    out = [{'pid': p['patient_id'],
            'name': pid_to_name.get(p['patient_id'], p['patient_id']),
            'age': p.get('age', ''), 'sex': p.get('sex', '')}
           for p in patients]
    return jsonify(out)


# ── admin: create user ────────────────────────────────────────────────────────

@app.route('/api/admin/create-user', methods=['POST'])
def admin_create_user():
    u, err = _require_login()
    if err: return err
    if u.get('role') != 'admin':
        return jsonify({'error': 'Forbidden'}), 403
    data = request.get_json(force=True) or {}
    name  = data.get('name', '')
    email = data.get('email', '')
    pw    = data.get('password', '')
    role  = data.get('role', 'patient')
    pid   = data.get('patient_id', '')
    ok, msg = db.create_user(email, pw, name=name, role=role, patient_id=pid)
    if not ok:
        return jsonify({'ok': False, 'message': msg}), 400
    if hasattr(db, 'log_audit'):
        db.log_audit(u.get('email', ''), 'create_user', email)
    return jsonify({'ok': True, 'message': msg})


# ── admin: delete user ────────────────────────────────────────────────────────

@app.route('/api/admin/user/<email>', methods=['DELETE'])
def admin_delete_user(email):
    u, err = _require_login()
    if err: return err
    if u.get('role') != 'admin':
        return jsonify({'error': 'Forbidden'}), 403
    if email == u.get('email'):
        return jsonify({'ok': False, 'error': 'Cannot delete your own account'}), 400
    db._write('DELETE FROM users WHERE email=?', (email.strip().lower(),))
    if hasattr(db, 'log_audit'):
        db.log_audit(u.get('email', ''), 'delete_user', email)
    return jsonify({'ok': True})


# ── run ───────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8502))
    app.run(host='0.0.0.0', port=port, debug=False)
