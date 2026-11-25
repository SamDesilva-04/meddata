# MHL MEDDATA — Patient Health Monitoring Platform

> A clinical-grade health monitoring web application built for **Micro Health Laboratories**, targeting Kerala's aging population and diaspora families.

---

## Overview

MHL MEDDATA is a multi-role Streamlit application that transforms raw lab results into actionable, human-readable health stories — powered by LLM AI, multilingual support, and a family monitoring dashboard designed for diaspora families tracking their parents' health remotely.

---

## Features

### Patient
- Personalised health dashboard with health score (0–100) and risk classification
- AI-generated plain-language summary of biomarker results (Groq + OpenRouter)
- Trend explorer — see every biomarker over time with reference-range strips
- Ask AI — conversational chat about your own lab results
- PDF health report download
- Secure inbox for doctor messages
- Medicine / prescription tracker
- **SOS button** — instantly alerts linked family members
- **Nearest Medical Centre** — emergency numbers (108 / 112) and Maps links
- Upload PDF / text lab reports for automatic parsing

### Family (Son / Diaspora Monitor)
- **Simplified view** — Next Visit countdown ring, Healthomograph (health score over time), plain-language AI summary
- **Advanced view** — full biomarker breakdown identical to patient view
- Patient location pin (📍 Kochi, Kerala)
- Floating toggle between simplified ↔ advanced
- Multilingual AI summaries (English / Malayalam / Tamil / Hindi)

### Clinician
- Cohort overview — heatmap of all patients × biomarkers
- Patient 360° view — full history, notes, prescriptions
- Secure messaging to individual patients

### Admin
- User management console
- Full audit log of all messages

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit 1.40+ |
| Database | SQLite (via Python `sqlite3`) |
| AI / LLM | Groq API → OpenRouter (multi-provider fallback) |
| PDF parsing | pdfplumber |
| PDF generation | ReportLab |
| Charts | Plotly |
| Auth | PBKDF2-SHA256 password hashing |
| Languages | English · Malayalam · Tamil · Hindi |

---

## Project Structure

```
MEDDATA/
├── app.py                  # Entry point, role-based routing
├── config.py               # Brand tokens, API settings
├── db.py                   # SQLite schema, seed data, all DB functions
├── agents.py               # Multi-provider LLM routing (Groq + OpenRouter)
├── analytics.py            # Health score, risk, trend computation
├── catalog.py              # 45-biomarker reference catalogue
├── charts.py               # Plotly chart components
├── ui.py                   # CSS theme, SVG components, HTML helpers
├── i18n.py                 # EN / ML / TA / HI translations
├── ingest.py               # PDF / text lab report parser
├── report.py               # PDF report generator
├── data/
│   └── biomarkers.json     # Reference ranges for 45 biomarkers
├── views/
│   ├── auth.py             # Login / sign-up page
│   ├── patient.py          # Patient dashboard views
│   ├── clinician.py        # Clinician views
│   ├── family.py           # Family monitor views
│   ├── admin.py            # Admin console
│   ├── shared.py           # Reusable components (AI card, chat box, etc.)
│   └── messages.py         # Secure messaging views
└── .streamlit/
    └── config.toml         # Light theme override
```

---

## Setup

### 1. Clone the repository
```bash
git clone https://github.com/ArunPrasad0105/HEALTH-CARE-APPLICATION-.git
cd HEALTH-CARE-APPLICATION-
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure API keys
Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.1-70b-versatile
open_router=your_openrouter_key_here
DEMO_SEED=1
```

Get a free Groq key at [console.groq.com](https://console.groq.com)  
Get a free OpenRouter key at [openrouter.ai](https://openrouter.ai)

### 4. Run
```bash
python -m streamlit run app.py
```

Open **http://localhost:8501**

---

## Demo Accounts

All accounts use password: **`demo1234`**

| Role | Email | Description |
|---|---|---|
| Patient | `ashwath@mhl.test` | Ashwath Kumar, 60M — T2D patient in Kochi |
| Family | `adarsh@mhl.test` | Adarsh Kumar — Ashwath's son monitoring from abroad |
| Clinician | `demo.doctor@mhl.test` | Dr. Priya Nair |
| Admin | `admin@mhl.test` | Admin console access |

---

## AI Pipeline

```
Patient MRN → db.history() → analytics.panel_summary()
  → analytics.to_text()   [text embedding of biomarker data]
  → Groq / OpenRouter API [LLM processing]
  → Human-language summary [displayed on dashboard]
```

The system automatically falls through multiple models if one is unavailable:
`llama-3.3-70b-versatile → llama-3.1-70b-versatile → llama-3.1-8b-instant → OpenRouter free models`

---

## Languages

Switch language from the sidebar — all AI summaries, UI labels, and chat responses are translated:

- 🇬🇧 English
- 🇮🇳 Malayalam (മലയാളം)
- 🇮🇳 Tamil (தமிழ்)
- 🇮🇳 Hindi (हिंदी)

---

## Built With

- [Streamlit](https://streamlit.io)
- [Groq](https://groq.com)
- [OpenRouter](https://openrouter.ai)
- [Plotly](https://plotly.com)
- [ReportLab](https://www.reportlab.com)

---

*MHL MEDDATA — Precision you can trust. Diagnostics that make a difference.*
