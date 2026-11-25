# Changelog — MHL MEDDATA

All notable changes to this project are documented here.
Versioning follows [Semantic Versioning](https://semver.org): **MAJOR.MINOR.PATCH**

- **MAJOR** — breaking changes or complete redesign
- **MINOR** — new features or significant enhancements
- **PATCH** — bug fixes, copy changes, minor UI tweaks

To revert to any version: `git checkout v<version>` (read-only) or `git reset --hard v<version>` (destructive).

---

## [v1.1.0] — 2026-11-25

### Added
- **MHL official branding** — CAP & JCI (USA) accreditation badges on login hero and sidebar
- **Rich footer** — full MHL contact block: locations (Doha · Kozhikode · Dubai), phone, email, website link, accreditation marks, disclaimer, version pill
- **MHL Kerala in Medical Centre popover** — "Book a test at MHL" link with branch listing and accreditation note
- **Version display** — `v{VERSION}` pill in sidebar and footer; `VERSION` constant in `config.py`
- **CHANGELOG.md** — this file; full release history going forward

### Changed
- `config.py` — added `VERSION`, `MHL_PHONE`, `MHL_EMAIL`, `MHL_WEBSITE`, `MHL_HQ_ADDRESS`, `MHL_LOCATIONS`, `MHL_ACCREDITATIONS`
- `ui.py` — `accred_badges(light)` helper; `footer()` rewritten with full MHL block; CSS for `.mhl-footer`, `.accred-badge`, `.accred-badge-light`, `.mhl-footer-version`
- `views/auth.py` — accreditation badge row added below tagline in login hero
- `views/patient.py` — Medical Centre popover expanded with MHL section
- `app.py` — sidebar shows accred badges + version pill below AI status

---

## [v1.0.0] — 2026-11-25

### Foundation release

#### Core platform
- Multi-role Streamlit app: **Patient**, **Family**, **Clinician**, **Admin**
- Role-based routing via `st.navigation`; `st.empty()` slot pattern prevents ghost login overlay
- PBKDF2-SHA256 password hashing (200,000 iterations)
- SQLite backend with module-level connection singleton (prevents stale `@st.cache_resource` reads)
- 4 demo accounts: `ashwath@mhl.test` (Patient), `adarsh@mhl.test` (Family), `demo.doctor@mhl.test` (Clinician), `admin@mhl.test` (Admin) — all password `demo1234`
- 122 seeded readings across 6 patients

#### AI pipeline
- Multi-provider LLM routing: **Groq** (6 models in priority order) → **OpenRouter** (free tier fallback)
- 404 / model-not-found errors skip immediately; transient errors get one retry
- Graceful offline summary if all providers exhausted
- AI sidebar status: green dot (connected) / amber dot (connecting)
- Raw API errors suppressed from UI

#### Patient dashboard
- Health score (0–100) with **?** tooltip explaining scoring formula
- **Longitudinal Health Index** chart (health score trend over visit dates)
- KPI cards: Overall Risk, In Range, Needs Attention, Improving — each with **?** tooltip
- **Reference-validated · N biomarkers · N visits** verification line
- Category radar chart + AI summary + PDF download
- Trend explorer — every biomarker over time with reference-range strips
- Ask AI — conversational chat about lab results (suggested prompts)
- Medicine / prescription tracker
- Upload PDF / text lab reports for automatic parsing
- **SOS button** — 3-state flow (idle → armed with family name → sent), red styling via CSS targeting
- **Nearest Medical Centre** — emergency numbers 108 / 112 / 102, Maps links

#### Family view
- **Simplified** (default): Next Visit countdown ring (SVG, colour-coded by urgency), Longitudinal Health Index chart, plain-language AI summary (no jargon), patient location pin
- **Advanced**: full biomarker breakdown (read-only), AI detailed summary
- Floating bottom-right toggle: Simplified ↔ Advanced (CSS `position:fixed`)
- Multilingual AI summary (English / Malayalam / Tamil / Hindi)

#### Clinician / Admin
- Cohort heatmap — all patients × biomarkers
- Patient 360° view — full history, notes, prescriptions
- Secure messaging — inbox, unread badge, doctor → patient messages
- Admin console — user management, full audit log

#### Multilingual support
- Language picker: English · Malayalam (മലയാളം) · Tamil (தமிழ்) · Hindi (हिंदी)
- All AI summaries, UI labels, and chat responses translated

#### Developer
- `config.py` — brand tokens, API settings, roles
- `analytics.py` — health score, risk, trend, alert computation
- `catalog.py` — 45-biomarker reference catalogue
- `charts.py` — Plotly chart components (trend, radar, spark)
- `ui.py` — global CSS theme, SVG components, HTML helpers, tooltip system
- `i18n.py` — translation dict + language picker
- `ingest.py` — PDF / text lab report parser (pdfplumber)
- `report.py` — PDF report generator (ReportLab)
- `agents.py` — multi-provider LLM routing (Groq + OpenRouter)
- README.md, .gitignore, LICENSE
