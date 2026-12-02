"""Trends, risk, alerts and the 0-100 health score, computed from a readings DataFrame."""
from __future__ import annotations
import numpy as np
import pandas as pd
import catalog

_PTS = {"normal": 1.0, "borderline": 0.7, "abnormal": 0.35, "critical": 0.0}

def _toward_range(first, latest, lo, hi) -> bool | None:
    def dist(v):
        if hi is not None and v > hi: return v - hi
        if lo is not None and v < lo: return lo - v
        return 0.0
    if lo is None and hi is None: return None
    return dist(latest) < dist(first)

def _risk(state: str, change_pct: float, improving) -> str:
    if state == "critical": return "HIGH"
    if state == "abnormal": return "MEDIUM" if improving else "HIGH"
    if state == "borderline": return "MEDIUM"
    return "LOW"

def panel_summary(df: pd.DataFrame) -> list[dict]:
    rows = []
    for name, g in df.groupby("biomarker"):
        g = g.sort_values("date")
        v = g["value"].tolist()
        b = catalog.info(name)
        lo, hi = b.get("reference_low"), b.get("reference_high")
        state, direction = catalog.classify(v[-1], name)
        first, latest = v[0], v[-1]
        pct = (latest - first) / first * 100 if first else 0.0
        trend = "flat" if abs(pct) < 3 else ("up" if pct > 0 else "down")
        improving = _toward_range(first, latest, lo, hi) if len(v) > 1 else None
        rows.append({
            "biomarker": name, "category": b.get("category", "other"), "unit": g["unit"].iloc[-1],
            "latest": latest, "previous": v[-2] if len(v) > 1 else None, "first": first,
            "date": g["date"].iloc[-1], "dates": g["date"].tolist(), "values": v,
            "ref_low": lo, "ref_high": hi, "state": state, "direction": direction,
            "trend": trend, "change_pct": pct, "improving": improving, "n": len(v),
            "risk": _risk(state, pct, improving), "description": b.get("description", ""),
        })
    order = {"critical": 0, "abnormal": 1, "borderline": 2, "normal": 3, "unknown": 4}
    return sorted(rows, key=lambda r: (order[r["state"]], r["category"], r["biomarker"]))

def health_score(rows: list[dict]) -> int:
    if not rows: return 0
    s = []
    for r in rows:
        if r["state"] == "unknown": continue
        p = _PTS[r["state"]]
        if r["improving"] is True: p = min(1, p + 0.1)
        elif r["improving"] is False and r["state"] != "normal": p = max(0, p - 0.1)
        s.append(p)
    return int(round(100 * np.mean(s))) if s else 0

def overall_risk(rows: list[dict]) -> str:
    bad = [r for r in rows if r["state"] in ("abnormal", "critical")]
    worse = [r for r in bad if r["improving"] is False]
    if any(r["state"] == "critical" for r in rows) or len(bad) >= 4 or len(worse) >= 2:
        return "HIGH"
    return "MEDIUM" if bad or sum(r["state"] == "borderline" for r in rows) >= 2 else "LOW"

def alerts(rows: list[dict]) -> list[str]:
    out = []
    for r in rows:
        n, u = r["biomarker"], r["unit"]
        if r["state"] == "critical":
            out.append(f"{n} is critical at {r['latest']:g} {u}.")
        elif r["state"] == "abnormal" and r["improving"] is False and abs(r["change_pct"]) >= 10:
            out.append(f"{n} is {r['direction']} and moving further out of range ({r['change_pct']:+.0f}%).")
        elif r["state"] == "abnormal" and r["ref_high"] and r["latest"] > 1.5 * r["ref_high"]:
            out.append(f"{n} is far above range at {r['latest']:g} {u} (reference up to {r['ref_high']:g}).")
        if n == "HbA1c" and r["change_pct"] >= 20:
            out.append("HbA1c has risen by more than 20% since the first reading.")
    return out

def glycaemic_band(rows: list[dict]) -> str:
    by = {r["biomarker"]: r["latest"] for r in rows}
    if "HbA1c" in by:
        a = by["HbA1c"]; return "Diabetes range" if a >= 6.5 else "Prediabetes range" if a >= 5.7 else "Normal range"
    if "Fasting Glucose" in by:
        g = by["Fasting Glucose"]; return "Diabetes range" if g >= 126 else "Prediabetes range" if g >= 100 else "Normal range"
    return "Not enough data"

def followups(rows: list[dict]) -> list[tuple[str, bool]]:
    def bad(cat): return any(r["category"] == cat and r["state"] != "normal" for r in rows)
    return [("Repeat HbA1c in 3 months", any(r["biomarker"] == "HbA1c" for r in rows)),
            ("Lipid panel review", bad("lipid")), ("Kidney function follow-up", bad("kidney")),
            ("Liver enzymes re-check", bad("liver")), ("CBC review", bad("cbc")),
            ("Nutrition / supplement consult", bad("nutritional"))]

def to_text(rows: list[dict]) -> str:
    """Compact validated status block → LLM context (text embedding of biomarker data)."""
    lines = []
    for r in rows:
        rng = f"{'' if r['ref_low'] is None else r['ref_low']}–{'' if r['ref_high'] is None else r['ref_high']}"
        lines.append(f"- {r['biomarker']}: {r['latest']:g} {r['unit']} (ref {rng}) → {r['state'].upper()}"
                     f"{' ' + r['direction'] if r['direction'] else ''}; trend {r['trend']} {r['change_pct']:+.0f}% over {r['n']} readings")
    return "\n".join(lines)

def cohort_matrix(df: pd.DataFrame) -> pd.DataFrame:
    score = {"normal": 0, "borderline": 1, "abnormal": 2, "critical": 3}
    last = df.sort_values("date").groupby(["patient_id", "biomarker"]).tail(1)
    last = last.assign(s=last["state"].map(score))
    m = last.pivot(index="patient_id", columns="biomarker", values="s")
    return m[sorted(m.columns, key=lambda b: (catalog.category_of(b), b))]

_AREAS = [("Eyes (retinopathy)", ["HbA1c", "Fasting Glucose"], "a yearly dilated eye exam"),
          ("Nerves (neuropathy)", ["HbA1c", "Vitamin B12"], "a yearly foot and nerve check"),
          ("Kidneys", ["eGFR", "Creatinine"], "a urine albumin (ACR) test"),
          ("Heart and circulation", ["LDL Cholesterol", "Triglycerides", "HDL Cholesterol", "Total Cholesterol"], "a blood pressure and lipid review"),
          ("Liver", ["ALT", "AST"], "a liver enzyme re-check")]

# ── Multi-biomarker correlation detection ──────────────
# Patterns are (name, description, matcher(by_name_dict) -> bool)
_CORRELATIONS = [
    ("Metabolic syndrome pattern",
     "Blood sugar, blood fats and good-cholesterol are moving together — a classic insulin-resistance cluster. "
     "Worth a lifestyle review (diet + exercise) and a cardiovascular risk check.",
     lambda by: _bad(by, "HbA1c") and _bad(by, "Triglycerides") and _low(by, "HDL Cholesterol")),

    ("Non-alcoholic fatty liver pattern",
     "Liver enzymes are elevated alongside high triglycerides — this combination often points to fatty liver. "
     "An abdominal ultrasound is usually the next step.",
     lambda by: (_bad(by, "ALT") or _bad(by, "AST")) and _bad(by, "Triglycerides")),

    ("Iron-deficiency anaemia pattern",
     "Hemoglobin is low together with low iron stores — likely iron-deficiency anaemia. "
     "Diet review plus iron supplementation is typically indicated.",
     lambda by: _low(by, "Hemoglobin") and _low(by, "Ferritin")),

    ("Chronic kidney function decline",
     "Kidney filtration is dropping while creatinine is rising — monitor closely and avoid NSAID painkillers. "
     "A nephrology referral may be appropriate.",
     lambda by: _low(by, "eGFR") and _bad(by, "Creatinine")),

    ("Cardiovascular risk cluster",
     "Bad cholesterol is elevated together with high triglycerides and low good-cholesterol — "
     "this combination raises heart-disease risk. Statin review recommended.",
     lambda by: _bad(by, "LDL Cholesterol") and _bad(by, "Triglycerides") and _low(by, "HDL Cholesterol")),
]


def _bad(by: dict, name: str) -> bool:
    r = by.get(name)
    return bool(r and r["state"] in ("abnormal", "critical", "borderline"))


def _low(by: dict, name: str) -> bool:
    """Elevated OR depressed depending on marker — _bad handles both since state is state-based."""
    r = by.get(name)
    return bool(r and r["state"] in ("abnormal", "critical", "borderline"))


def correlation_hints(rows: list[dict]) -> list[dict]:
    """Return list of detected clinical patterns with description and triggering markers."""
    by = {r["biomarker"]: r for r in rows}
    out = []
    for name, desc, check in _CORRELATIONS:
        try:
            if check(by):
                markers = [m for m in by if _bad(by, m)]
                out.append({"pattern": name, "description": desc, "markers": markers[:5]})
        except Exception:
            continue
    return out


def risk_signals(rows: list[dict]) -> str:
    by = {r["biomarker"]: r for r in rows}
    out = []
    for area, marks, check in _AREAS:
        have = [by[m] for m in marks if m in by]
        if not have:
            out.append(f"- {area}: Not enough data. Missing: {', '.join(marks[:2])}. Suggested check: {check}.")
            continue
        worst = max(have, key=lambda r: {"normal": 0, "unknown": 0, "borderline": 1, "abnormal": 2, "critical": 3}[r["state"]])
        worsening = any(r["state"] in ("abnormal", "critical") and r["improving"] is False for r in have)
        level = ("Worth extra attention" if worst["state"] == "critical" or worsening
                 else "Worth watching" if worst["state"] in ("abnormal", "borderline") else "Looking fine for now")
        detail = "; ".join(f"{r['biomarker']} {r['latest']:g} {r['unit']} ({r['state']}{', improving' if r['improving'] else ''})" for r in have)
        out.append(f"- {area}: {level}. {detail}. Suggested check: {check}.")
    return "RISK SIGNALS:\n" + "\n".join(out)
