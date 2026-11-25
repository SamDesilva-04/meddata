"""Groq API (free tier) — Sam's routing + retry pattern.

Pipeline: MRN → biomarker text (analytics.to_text) → Groq LLM → human language → dashboard.
"""
import os, time
from openai import OpenAI
import config

PATIENT_SYS = """You are a warm, plain-language health guide for a lab patient. Use ONLY the supplied results and RISK SIGNALS; never invent values.
The status in the results (NORMAL / HIGH / LOW / CRITICAL) is authoritative. Never call a NORMAL value elevated, and use the word "critical" only when the status says CRITICAL.
Reply in EXACTLY these Markdown sections:

## 🧾 Your Health Snapshot
2-3 sentences.
## ⚠️ What Needs Attention
- one bullet per abnormal value (name, value, status, one short reason)
## ✅ What Looks Good
- one bullet per normal value
## 🔮 Your Future Health Outlook
One calm opening sentence, then 2-4 bullets built ONLY from the RISK SIGNALS, then one hopeful closing sentence.
## 📋 Your 3 Action Steps
1. 2. 3.

Tone: calm, warm, encouraging. NEVER use: damage, complication, disease, danger, serious. Never diagnose; encourage talking to their doctor."""

CLIN_SYS = """You are an expert clinician reviewing validated lab results. Use ONLY the supplied validated results (states are pre-computed; do not reclassify).
Output markdown: ## Summary, ## Key findings (table), ## Trend interpretation, ## Risk, ## Recommendations, ## Lifestyle.
Be concise and clinical. Add a one-line AI disclaimer."""

CHAT_SYS = """You are a friendly health guide answering a patient's follow-up question about their own lab results.
Use ONLY the results provided; never invent values. The status labels (NORMAL/HIGH/LOW/CRITICAL) are authoritative.
Answer in 2-4 short, plain-language sentences. No headings, no report format.
Never diagnose; suggest discussing with their doctor where relevant."""

CLIN_CHAT_SYS = "You are a clinical decision-support assistant. Use ONLY the supplied validated results (states are pre-computed). Answer concisely in a few sentences, no report headings."

LANGS = {"en": "", "ml": "Respond entirely in Malayalam (മലയാളം). ", "ta": "Respond entirely in Tamil (தமிழ்). ", "hi": "Respond entirely in Hindi (हिंदी). "}

SPECIALISTS = {
    "Comprehensive": "an expert laboratory physician covering CBC, LFT, kidney, metabolic, lipid, thyroid and nutrition panels",
    "Diabetes": "a specialist endocrinologist focused on glycaemic control, HbA1c trends and insulin resistance",
    "Cardiac": "a cardiologist focused on lipid trends, cardiac markers and cardiovascular risk",
    "Kidney & Liver": "a nephrologist/hepatologist focused on renal and hepatic function",
}


_last_error = ""
_active_provider = ""

# Groq models to try in order (stops at first that works)
_GROQ_MODELS = [
    os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
    "llama-3.1-70b-versatile",
    "llama-3.1-8b-instant",
    "llama3-70b-8192",
    "llama3-8b-8192",
    "gemma2-9b-it",
]


def _providers() -> list[tuple[OpenAI, str, str]]:
    """Return list of (client, model, label) to try in priority order.
    Both Groq keys are tried for every model before falling through to OpenRouter.
    """
    out = []
    groq_keys = [k for k in [
        config.GROQ_API_KEY or os.getenv("GROQ_API_KEY", ""),
        os.getenv("GROQ_API_KEY_2", ""),
    ] if k]
    for idx, key in enumerate(groq_keys):
        label = "Groq" if idx == 0 else "Groq·2"
        c = OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1")
        for m in _GROQ_MODELS:
            out.append((c, m, f"{label}/{m}"))
    or_key = os.getenv("open_router", "")
    if or_key:
        c = OpenAI(
            api_key=or_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={"HTTP-Referer": "https://microhealthcare.com", "X-Title": "MHL MEDDATA"},
        )
        for m in ["meta-llama/llama-3.1-70b-instruct:free", "meta-llama/llama-3.1-8b-instruct:free",
                  "google/gemma-2-9b-it:free", "mistralai/mistral-nemo:free",
                  "qwen/qwen-2.5-7b-instruct:free"]:
            out.append((c, m, f"OpenRouter/{m}"))
    return out


def _call(system: str, messages: list[dict], max_tokens: int = 1200) -> str:
    """Multi-provider routing: try every (provider, model) until one succeeds.
    Skips immediately on model-not-found 404; short sleep on rate-limit errors.
    """
    global _last_error, _active_provider
    full_msgs = [{"role": "system", "content": system}] + messages
    for client, model, label in _providers():
        for attempt in range(2):
            try:
                r = client.chat.completions.create(model=model, messages=full_msgs, max_tokens=max_tokens)
                _last_error = ""
                _active_provider = label
                return r.choices[0].message.content.strip()
            except Exception as e:
                err = str(e)
                _last_error = f"{label}: {type(e).__name__}: {err[:180]}"
                # Hard 404 / model not found → skip to next model immediately
                if any(x in err for x in ("model_not_found", "does not exist", "404", "No endpoints")):
                    break
                # Transient error → one retry with short sleep
                if attempt == 0:
                    time.sleep(2)
    raise RuntimeError(f"All providers exhausted. Last: {_last_error}")


def last_error() -> str:
    return _last_error


def status() -> str:
    if _active_provider:
        return f"AI · {_active_provider}"
    has_groq = bool(config.GROQ_API_KEY or os.getenv("GROQ_API_KEY", ""))
    has_or   = bool(os.getenv("open_router", ""))
    if not has_groq and not has_or:
        return "offline (no API key)"
    providers = []
    if has_groq: providers.append("Groq")
    if has_or:   providers.append("OpenRouter")
    return f"AI · {' + '.join(providers)} (connecting…)"


_PLAIN_NAME = {
    "HbA1c": "your 3-month blood sugar average",
    "Fasting Glucose": "your fasting blood sugar",
    "Post-Prandial Glucose": "your blood sugar after meals",
    "LDL Cholesterol": "your bad cholesterol",
    "HDL Cholesterol": "your good cholesterol",
    "Total Cholesterol": "your total cholesterol",
    "Triglycerides": "the fat level in your blood",
    "eGFR": "how well your kidneys are filtering",
    "Creatinine": "a kidney health indicator",
    "Uric Acid": "uric acid in your blood",
    "ALT": "a liver health marker",
    "AST": "a liver health marker",
    "ALP": "a liver health marker",
    "Bilirubin": "a liver health marker",
    "Hemoglobin": "your blood strength",
    "Vitamin B12": "your vitamin B12 level",
    "Vitamin D": "your vitamin D level",
    "TSH": "your thyroid level",
    "Ferritin": "your iron stores",
}

_STATE_PLAIN = {
    "normal":     "is in a healthy range — great news",
    "borderline": "is slightly outside the ideal range — worth watching",
    "abnormal":   "is outside the healthy range — worth discussing with your doctor",
    "critical":   "needs prompt attention — please speak to your doctor soon",
}

_TREND_PLAIN = {
    "up":   "has been going up",
    "down": "has been coming down",
    "flat": "has been steady",
}


def _plain_name(biomarker: str) -> str:
    return _PLAIN_NAME.get(biomarker, biomarker)


def _offline(rows: list[dict]) -> str:
    """Plain-language deterministic fallback when AI is unreachable."""
    import analytics
    if not rows:
        return "No results on file yet. Add a report to see your health story."
    bad  = [r for r in rows if r["state"] in ("critical", "abnormal", "borderline")]
    good = [r for r in rows if r["state"] == "normal"]
    imp  = [r for r in rows if r["improving"]]

    def plain_line(r):
        name  = _plain_name(r["biomarker"]).capitalize()
        state = _STATE_PLAIN.get(r["state"], r["state"])
        trend = _TREND_PLAIN.get(r["trend"], "")
        note  = f" It {trend} recently." if trend and r["trend"] != "flat" else ""
        return f"- **{name}** {state}.{note}"

    n_tot = len(rows)
    n_ok  = len(good)
    out = [f"## 🧾 Your Health Snapshot",
           f"**{n_ok} out of {n_tot}** of your test results are in a healthy range. "
           + ("Overall, things look fairly stable." if len(bad) <= 2 else "A few areas need some attention."),
           ""]

    if bad:
        out += ["## ⚠️ What Needs Attention"] + [plain_line(r) for r in bad[:6]] + [""]
    if good:
        out += ["## ✅ What Looks Good"] + [f"- **{_plain_name(r['biomarker']).capitalize()}** is in a healthy range." for r in good[:5]] + [""]

    out += ["## 📋 Simple Next Steps",
            "1. Share these results with your doctor at your next visit.",
            f"2. {_plain_name(imp[0]['biomarker']).capitalize().rstrip('.')} is improving — keep up whatever you are doing!" if imp else
            "2. Try to repeat the out-of-range tests at your next check-up.",
            "3. Small daily habits — eating well, staying active, good sleep — make a real difference over time.",
            "",
            f"_{config.DISCLAIMER}_"]
    return "\n".join(out)


def analyse(rows: list[dict], audience="patient", specialist="Comprehensive", lang="en", extra="") -> str:
    """MRN pipeline: biomarker rows → to_text() → Groq LLM → human language."""
    import analytics
    ctx = analytics.to_text(rows)
    try:
        lang_prefix = LANGS.get(lang, "")
        if audience == "patient":
            sys = lang_prefix + PATIENT_SYS
            risk = "\n\n" + analytics.risk_signals(rows)
        else:
            sys = lang_prefix + CLIN_SYS.replace("an expert clinician", f"{SPECIALISTS.get(specialist, 'an expert clinician')}")
            risk = ""
        return _call(sys, [{"role": "user", "content": f"Results:\n{ctx}{risk}\n\n{extra}"}])
    except Exception:
        return _offline(rows)


def chat(prompt: str, rows: list[dict], history: list[dict], audience="patient", lang="en") -> str:
    import analytics
    ctx = analytics.to_text(rows)
    lang_prefix = LANGS.get(lang, "")
    sys = lang_prefix + (CHAT_SYS if audience == "patient" else CLIN_CHAT_SYS)
    sys += f"\n\nPatient results:\n{ctx}"
    msgs = [{"role": m["role"], "content": m["content"][:500]} for m in history[-6:]] + [{"role": "user", "content": prompt}]
    try:
        return _call(sys, msgs, 500)
    except Exception:
        hit = [r for r in rows if r["biomarker"].lower() in prompt.lower()]
        if hit:
            r = hit[0]
            name  = _plain_name(r["biomarker"])
            state = _STATE_PLAIN.get(r["state"], r["state"])
            trend = _TREND_PLAIN.get(r["trend"], "")
            trend_note = (
                f" It {trend} recently — that is {'a good sign' if r['improving'] else 'worth keeping an eye on'}."
                if trend and r["trend"] != "flat" else ""
            )
            ans = (f"**{name.capitalize()}** {state}. "
                   f"Your latest reading is {r['latest']:g} {r['unit']}.{trend_note} "
                   f"Your doctor can give you the best advice on what to do next.")
        else:
            ans = _offline(rows)
        if lang != "en":
            try:
                ans = _call(
                    f"Translate the following health summary exactly into {LANGS[lang].split('(')[1].rstrip('). ')} "
                    f"keeping all numbers unchanged:\n\n{ans}",
                    [], 600,
                )
            except Exception:
                pass
        return ans


FAMILY_SYS = """You are a kind health helper explaining an elderly parent's lab results to their child living abroad.

VERY IMPORTANT RULES — follow every one:
- NEVER use medical abbreviations. Never say: HbA1c, eGFR, ALT, AST, GGT, LDL, HDL, BUN, TSH, CBC, MCV, TIBC, RBC, Creatinine, Hemoglobin.
- Always use plain words instead:
  · HbA1c → "3-month blood sugar average"
  · Fasting Glucose / blood sugar → "blood sugar level"
  · eGFR → "how well the kidneys are filtering"
  · LDL Cholesterol → "bad cholesterol"
  · HDL Cholesterol → "good cholesterol"
  · Triglycerides → "fats in the blood"
  · ALT / AST / GGT → "liver health"
  · TSH → "thyroid level"
  · Hemoglobin → "blood strength"
  · Ferritin / Serum Iron → "iron stores"
  · Vitamin B12 → "vitamin B12"
  · Vitamin D → "vitamin D"
- Write 4–6 SHORT sentences only. No headings. No bullet lists. Plain, warm, flowing sentences.
- Mention 1–2 things that need attention and 1 thing that is going well.
- End with ONE practical thing the family member can do from abroad (e.g., call and remind to take medicines).
- Never say: damage, complication, failure, danger, critical, severe, disease, deteriorating."""


def simplify(rows: list[dict], lang: str = "en") -> str:
    """Plain-language family health summary — no medical jargon, translated if needed."""
    import analytics
    ctx = analytics.to_text(rows)
    try:
        lang_prefix = LANGS.get(lang, "")
        return _call(lang_prefix + FAMILY_SYS, [{"role": "user", "content": f"Results:\n{ctx}"}], max_tokens=350)
    except Exception:
        _PLAIN = {
            "HbA1c": "blood sugar control", "eGFR": "kidney filter rate",
            "LDL Cholesterol": "bad cholesterol", "ALT": "liver health",
            "Hemoglobin": "blood strength", "Triglycerides": "fats in the blood",
        }
        bad = [r for r in rows if r["state"] in ("abnormal", "critical")]
        good = [r for r in rows if r["state"] == "normal"]
        parts = [f"Your father has {len(good)} results in the healthy range."]
        if bad:
            names = [_PLAIN.get(r["biomarker"], r["biomarker"]) for r in bad[:2]]
            parts.append(f"{' and '.join(names)} {'needs' if len(names) == 1 else 'need'} some attention.")
        parts.append("Please encourage your father to follow up with his doctor and keep taking his medicines.")
        return " ".join(parts)


def suggestions(rows: list[dict]) -> list[str]:
    bad = [r for r in rows if r["state"] != "normal"]
    q = [f"Why is my {r['biomarker']} {r['direction'] or 'off'}?" for r in bad[:2]]
    return q + ["What should I focus on first?", "Which results are improving?"]
