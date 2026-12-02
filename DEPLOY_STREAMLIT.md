# Deploy MHL MEDDATA to Streamlit Cloud (mobile-ready)

The Streamlit app at `app.py` is now mobile-responsive and ready for Streamlit Cloud.
This gives you a **second URL** (e.g. `mhl-meddata.streamlit.app`) optimised for phones,
while http://54.174.65.164 keeps serving the desktop Flask version.

## One-time setup

### 1. Push the repo to GitHub

The Streamlit Cloud deploy reads from a GitHub repo.

```bash
cd S:/Work/MEDDATA
git add app.py views/ ui.py db.py agents.py analytics.py catalog.py charts.py config.py i18n.py ingest.py report.py notifier.py s3_logger.py requirements.txt .streamlit/config.toml .streamlit/secrets.toml.example DEPLOY_STREAMLIT.md
git commit -m "Mobile-responsive Streamlit app"
git push origin main
```

**Do NOT** commit `.env`, `.streamlit/secrets.toml`, or `meddata.db` — they are already in `.gitignore`.

### 2. Create the Streamlit Cloud app

1. Go to **https://share.streamlit.io** (log in with the GitHub account that owns the repo).
2. Click **Create app** → **From existing repo**.
3. Fill the form:
   - **Repository:** `<your-github-username>/MEDDATA`
   - **Branch:** `main`
   - **Main file path:** `app.py`
   - **App URL:** `mhl-meddata` (or anything else — this becomes the subdomain)
4. Click **Deploy**.

First build takes 2–4 minutes (installs numpy, pandas, plotly, etc).

### 3. Add the API keys as secrets

Once deployed, the app will show "offline (no API key)" until you add secrets:

1. On the app page, click **⋮ → Settings → Secrets**.
2. Paste this (replace the placeholders with your real keys):

```toml
OPENROUTER_API_KEY = "sk-or-v1-YOUR_OPENROUTER_KEY_HERE"
open_router        = "sk-or-v1-YOUR_OPENROUTER_KEY_HERE"
GROQ_API_KEY       = "gsk_YOUR_GROQ_KEY_HERE"
DEMO_SEED          = "1"
```

> The real keys are in your local `.env` on EC2 and the `.streamlit/secrets.toml.example`
> template. Never commit them.

3. Click **Save**. The app auto-reboots.

### 4. Open on your phone

Visit the URL Streamlit gave you — for example:
`https://mhl-meddata.streamlit.app`

**Demo credentials (same as the EC2 app):**

| Role      | Email                | Password     |
| --------- | -------------------- | ------------ |
| Patient   | ashwath@mhl.test     | demo1234     |
| Family    | adarsh@mhl.test      | demo1234     |
| Clinician | demo.doctor@mhl.test | demo1234     |
| Admin     | admin@mhl.test       | demo1234     |

The data starts fresh on Streamlit Cloud (its own SQLite file) — the demo seed runs on
first boot so the sample MRN1 patient and all 45 biomarkers are populated automatically.

## What's mobile-responsive

The `MOBILE_CSS` block in `ui.py` applies at `max-width: 640px`:

- **All `st.columns(...)` collapse to 1-column stacks** so KPI cards and charts stack vertically.
- **Buttons grow to 44px minimum height** (Apple's touch guideline) and go full-width.
- **Inputs use 16px font-size** so iOS doesn't zoom when focused.
- **Sidebar takes 85% of screen width** when opened via the hamburger menu, and starts
  collapsed by default on phones (`initial_sidebar_state="auto"`).
- **Tabs scroll horizontally** when there are more than fit on screen.
- **Chat input sticks to bottom** for the Ask AI page.
- **Dataframes and tables scroll horizontally** instead of overflowing the viewport.
- **Streamlit footer hidden** to save vertical space.

## What works end-to-end

Full parity with the desktop app:

- Login + patient signup with auto-MRN
- Patient dashboard (health score, risk, in-range count, abnormal count, improving count)
- Multilingual AI summary (EN / TA / ML / HI)
- Correlation hints (metabolic syndrome, NAFLD, anaemia, CKD, CVD risk)
- Biomarker trends + category radar (via Plotly, touch-friendly)
- Ask AI chat
- Upload PDF (uses the phone's file picker or camera)
- Clinician cohort + patient-360 + pending reviews + secure messaging
- Family dashboard (loved-one view)
- Admin console (users, audit log, appointment reminders)
- Dark mode toggle
- Language picker (4 languages)

## Troubleshooting

**"offline (no API key)"** — Secrets weren't saved. Go to Settings → Secrets, paste the TOML, Save.

**App restart loops** — Check the logs panel in Streamlit Cloud. Most common cause: a module from `requirements.txt` failed to install. Usually fixed by pinning versions.

**Database wipes on every restart** — Streamlit Cloud's filesystem is ephemeral. The `DEMO_SEED=1` env var ensures the seed runs on boot so you always have a working demo. For a real persistent deployment, point `DATABASE_URL` at a hosted Postgres.

**"Looking good" on a phone** — Open https://mhl-meddata.streamlit.app in Chrome/Safari on your phone (or DevTools → mobile emulation at 375×812 for iPhone).
