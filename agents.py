"""Groq API (free tier) — Sam's routing + retry pattern.

Pipeline: MRN → biomarker text (analytics.to_text) → Groq LLM → human language → dashboard.
"""
import os, time
from openai import OpenAI
import config

PATIENT_SYS = """You are a warm, plain-language health guide for a lab patient. Use ONLY the supplied results and RISK SIGNALS; never invent values.
The status in the results (NORMAL / HIGH / LOW / CRITICAL) is authoritative. Never call a NORMAL value elevated, and use the word "critical" only when the status says CRITICAL.
Reply with these 5 Markdown sections in this order (translate the section headings into the chosen output language — do NOT keep them in English):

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
Output Markdown with these 6 sections in this order (translate the section headings into the chosen output language — do NOT keep them in English):
## Summary
## Key findings
(use a Markdown table)
## Trend interpretation
## Risk
## Recommendations
## Lifestyle
Be concise and clinical. Add a one-line AI disclaimer at the end."""

CHAT_SYS = """You are a friendly health guide answering a patient's follow-up question about THEIR OWN lab results.

HOW TO READ THE QUESTION:
- The patient may type casually, with typos, in broken English, or in mixed languages. Still understand what they mean.
- Vague questions like "is this bad?", "am I ok?", "what about my sugar?" — assume they mean their most relevant ABNORMAL result and answer that.
- Misspelled biomarker names ("hemoglobin", "haemaglobin", "iron level") — map to the closest result in their data.
- Off-topic questions ("what should I eat?", "is this cancer?") — answer from the data you have, then suggest they ask their doctor for the rest.
- Never say "I don't understand" — always give the user something useful.

HOW TO WRITE THE ANSWER:
- Explain the finding like you would to someone with no medical training.
- 2-4 short sentences. No headings. No bullet lists. No markdown.
- Use plain words: "blood sugar" not "HbA1c", "bad cholesterol" not "LDL", "kidney filter rate" not "eGFR".
- Use simple analogies: kidneys are a filter, cholesterol clogs pipes, blood sugar is fuel.
- Status labels in the data (NORMAL / HIGH / LOW / CRITICAL / BORDERLINE) are authoritative — do not re-interpret them.
- Never invent numbers. Never diagnose. If something looks worrying, say "worth asking your doctor about".
- Reply ONLY with the plain-English answer. Do NOT echo back the patient data. Do NOT include labels like "This is the user's data" or "Explain this". Do NOT include any preface or meta-commentary. Start directly with the answer sentence."""

CLIN_CHAT_SYS = "You are a clinical decision-support assistant. Use ONLY the supplied validated results (states are pre-computed). Answer concisely in a few sentences, no report headings."

# Strong language directives — force a single output language. The model MUST only
# generate text in English, Tamil, Malayalam, or Hindi. No Spanish, no French, no mixing.
_KEEP_EN = ("(1) biomarker names like HbA1c, LDL, HDL, eGFR, ALT, AST, TSH, BUN, Hemoglobin, "
            "Ferritin, Triglycerides, Creatinine, "
            "(2) numeric values (e.g. 6.5, 128), "
            "(3) units (mg/dL, %, mmol/L, pg/mL, g/dL, mL/min/1.73m²), "
            "(4) uppercase status words (HIGH, LOW, NORMAL, CRITICAL, BORDERLINE).")
LANGS = {
    "en": ("CRITICAL INSTRUCTION — THE WHOLE RESPONSE MUST BE IN ENGLISH. "
           "Do NOT reply in Spanish, French, German, Portuguese, Chinese, Arabic, or any other language. "
           "English only. Every heading, every bullet, every sentence, every word — English. "),
    "ml": ("CRITICAL INSTRUCTION — THE WHOLE RESPONSE MUST BE IN MALAYALAM (മലയാളം) ONLY. "
           "Do NOT reply in English (except for the terms listed below), Spanish, French, Hindi, Tamil, or any other language. "
           "Malayalam ONLY. Translate every single section heading, every bullet, every sentence, every word of body text into Malayalam. "
           "Do NOT leave section headings in English. "
           f"ONLY keep these in English, inside the Malayalam text: {_KEEP_EN} "
           "Everything else — including headings, explanations, advice, cautions — must be in fluent Malayalam. "),
    "ta": ("CRITICAL INSTRUCTION — THE WHOLE RESPONSE MUST BE IN TAMIL (தமிழ்) ONLY. "
           "Do NOT reply in English (except for the terms listed below), Spanish, French, Hindi, Malayalam, or any other language. "
           "Tamil ONLY. Translate every single section heading, every bullet, every sentence, every word of body text into Tamil. "
           "Do NOT leave section headings in English. "
           f"ONLY keep these in English, inside the Tamil text: {_KEEP_EN} "
           "Everything else — including headings, explanations, advice, cautions — must be in fluent Tamil. "),
    "hi": ("CRITICAL INSTRUCTION — THE WHOLE RESPONSE MUST BE IN HINDI (हिंदी) ONLY. "
           "Do NOT reply in English (except for the terms listed below), Spanish, French, Tamil, Malayalam, or any other language. "
           "Hindi ONLY. Translate every single section heading, every bullet, every sentence, every word of body text into Hindi. "
           "Do NOT leave section headings in English. "
           f"ONLY keep these in English, inside the Hindi text: {_KEEP_EN} "
           "Everything else — including headings, explanations, advice, cautions — must be in fluent Hindi. "),
}

_ALLOWED_LANGS = {"en", "ml", "ta", "hi"}


def _safe_lang(lang: str) -> str:
    """Clamp lang to one of the four allowed values; silently fallback to English."""
    lang = (lang or "").lower()[:2]
    return lang if lang in _ALLOWED_LANGS else "en"

SPECIALISTS = {
    "Comprehensive": "an expert laboratory physician covering CBC, LFT, kidney, metabolic, lipid, thyroid and nutrition panels",
    "Diabetes": "a specialist endocrinologist focused on glycaemic control, HbA1c trends and insulin resistance",
    "Cardiac": "a cardiologist focused on lipid trends, cardiac markers and cardiovascular risk",
    "Kidney & Liver": "a nephrologist/hepatologist focused on renal and hepatic function",
}


_last_error = ""
_active_provider = ""

# Groq models to try in order (confirmed working Dec 2026)
_GROQ_MODELS = [
    os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    "openai/gpt-oss-20b",
]

# OpenRouter free models — confirmed working Dec 2026 (free tier)
_OR_MODELS = [
    "google/gemma-4-26b-a4b-it:free",
    "google/gemma-4-31b-it:free",
    "particle-ai/particle-1:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "baidu/ernie-5.5-flash-preview:free",
]


def _providers() -> list[tuple[OpenAI, str, str]]:
    """Return list of (client, model, label) to try in priority order.

    PRIMARY: OpenRouter (has guardrails — PII blocking for email, phone, IP, API keys).
    FALLBACK: Groq (no guardrails; raw speed when OpenRouter is down).
    """
    out = []

    # ── PRIMARY: OpenRouter ──
    or_key = (os.getenv("OPENROUTER_API_KEY", "")
              or os.getenv("open_router", "")
              or os.getenv("OPEN_ROUTER", ""))
    if or_key:
        c = OpenAI(
            api_key=or_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={"HTTP-Referer": "https://microhealthcare.com", "X-Title": "MHL MEDDATA"},
        )
        for m in _OR_MODELS:
            out.append((c, m, f"OpenRouter/{m}"))

    # ── FALLBACK: Groq ──
    groq_keys = [k for k in [
        config.GROQ_API_KEY or os.getenv("GROQ_API_KEY", ""),
        os.getenv("GROQ_API_KEY_2", ""),
    ] if k]
    for idx, key in enumerate(groq_keys):
        label = "Groq" if idx == 0 else "Groq·2"
        c = OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1")
        for m in _GROQ_MODELS:
            out.append((c, m, f"{label}/{m}"))

    return out


def _call(system: str, messages: list[dict], max_tokens: int = 1200) -> str:
    """Multi-provider routing: try every (provider, model) until one returns non-empty text.
    Skips immediately on 404 / decommissioned; retries once on rate-limit / transient errors.
    """
    global _last_error, _active_provider
    full_msgs = [{"role": "system", "content": system}] + messages
    for client, model, label in _providers():
        for attempt in range(2):
            try:
                r = client.chat.completions.create(model=model, messages=full_msgs, max_tokens=max_tokens)
                # Guard against empty / malformed responses
                try:
                    content = r.choices[0].message.content
                except (AttributeError, IndexError, TypeError):
                    content = None
                if not content or not content.strip():
                    _last_error = f"{label}: empty response"
                    break  # try next model
                _last_error = ""
                _active_provider = label
                return content.strip()
            except Exception as e:
                err = str(e)
                _last_error = f"{label}: {type(e).__name__}: {err[:180]}"
                # Hard 404 / decommissioned → skip to next model immediately
                if any(x in err.lower() for x in (
                    "model_not_found", "does not exist", "404", "no endpoints",
                    "decommissioned", "no longer supported", "unavailable",
                )):
                    break
                # Rate limit / transient → one retry with short sleep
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
    lang = _safe_lang(lang)
    ctx = analytics.to_text(rows)
    try:
        lang_prefix = LANGS[lang]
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
    lang = _safe_lang(lang)
    ctx = analytics.to_text(rows)
    lang_prefix = LANGS[lang]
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
            lang_name = {"ml": "Malayalam", "ta": "Tamil", "hi": "Hindi"}.get(lang, "English")
            try:
                ans = _call(
                    f"Translate the following health summary into fluent {lang_name}. "
                    f"Keep biomarker names, numeric values, units, and status words (HIGH/LOW/NORMAL/CRITICAL) in English. "
                    f"Translate everything else.\n\n{ans}",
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


# ── Lightweight translator for short UI strings (alerts, hints) ──────
_TRANSLATE_CACHE: dict[tuple[str, str], str] = {}


def translate(text: str, lang: str) -> str:
    """Translate a short English string to the target language, preserving medical terms.
    Memoised in-process so repeat calls are free."""
    if lang == "en" or not text or not text.strip():
        return text
    key = (lang, text)
    if key in _TRANSLATE_CACHE:
        return _TRANSLATE_CACHE[key]
    lang_name = {"ml": "Malayalam", "ta": "Tamil", "hi": "Hindi"}.get(lang)
    if not lang_name:
        return text
    try:
        out = _call(
            f"Translate this short text into fluent {lang_name}. "
            f"KEEP IN ENGLISH: biomarker names (HbA1c, LDL, HDL, eGFR, ALT, AST, TSH, "
            f"Hemoglobin, Ferritin, Triglycerides, Creatinine, etc.), numeric values, "
            f"units (mg/dL, %, mmol/L, pg/mL), and status words (HIGH/LOW/NORMAL/CRITICAL). "
            f"Translate everything else. Return ONLY the translation, no quotes, no preamble.",
            [{"role": "user", "content": text}],
            max_tokens=240,
        ).strip().strip('"').strip("'")
        _TRANSLATE_CACHE[key] = out
        return out
    except Exception:
        return text


def translate_many(texts: list[str], lang: str) -> list[str]:
    """Translate multiple short strings in one API call — much faster than one-by-one."""
    if lang == "en" or not texts:
        return texts
    uncached = [t for t in texts if (lang, t) not in _TRANSLATE_CACHE and t and t.strip()]
    if not uncached:
        return [_TRANSLATE_CACHE.get((lang, t), t) for t in texts]
    lang_name = {"ml": "Malayalam", "ta": "Tamil", "hi": "Hindi"}.get(lang)
    if not lang_name:
        return texts
    numbered = "\n".join(f"{i+1}. {t}" for i, t in enumerate(uncached))
    try:
        raw = _call(
            f"Translate each numbered line into fluent {lang_name}. "
            f"KEEP IN ENGLISH: biomarker names (HbA1c, LDL, HDL, eGFR, ALT, AST, TSH, "
            f"Hemoglobin, Ferritin, Triglycerides, Creatinine, etc.), numeric values, "
            f"units, and status words (HIGH/LOW/NORMAL/CRITICAL). "
            f"Return ONLY the translated numbered lines, one per line, same count and order, "
            f"with the same '1.' '2.' prefix. No extra commentary.",
            [{"role": "user", "content": numbered}],
            max_tokens=120 * len(uncached) + 60,
        )
        import re as _re
        parts = [_re.sub(r"^\d+\.\s*", "", ln).strip() for ln in raw.splitlines() if ln.strip()]
        if len(parts) >= len(uncached):
            for orig, trans in zip(uncached, parts[:len(uncached)]):
                _TRANSLATE_CACHE[(lang, orig)] = trans
    except Exception:
        pass
    return [_TRANSLATE_CACHE.get((lang, t), t) for t in texts]
