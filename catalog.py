"""Biomarker reference catalogue and clinical-state classification."""
from __future__ import annotations
import json, re
from functools import lru_cache
from pathlib import Path

_FILE = Path(__file__).resolve().parent / "data" / "biomarkers.json"
BORDER = 0.10

CATEGORY_LABEL = {
    "metabolic": "Metabolic", "lipid": "Lipids", "kidney": "Kidney", "liver": "Liver",
    "cbc": "Blood count", "thyroid": "Thyroid", "nutritional": "Nutrition",
    "cardiac": "Cardiac", "inflammatory": "Inflammation", "electrolytes": "Electrolytes",
}

def _key(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

@lru_cache(maxsize=1)
def catalogue() -> dict[str, dict]:
    items = json.loads(_FILE.read_text(encoding="utf-8-sig"))
    for b in items:
        b["category"] = b["category"].lower()
    return {b["name"]: b for b in items}

@lru_cache(maxsize=1)
def _alias_map() -> dict[str, str]:
    m: dict[str, str] = {}
    for name, b in catalogue().items():
        m[_key(name)] = name
        for a in b.get("aliases", []):
            m.setdefault(_key(a), name)
    m.update({"glycosylated hba1 c blood test": "HbA1c", "haemoglobin": "Hemoglobin",
              "hb": "Hemoglobin", "fasting plasma glucose": "Fasting Glucose",
              "fasting blood sugar": "Fasting Glucose", "sgpt": "ALT", "sgot": "AST"})
    return m

def canonical(name: str) -> str | None:
    return _alias_map().get(_key(name))

def info(name: str) -> dict:
    return catalogue().get(name, {})

def category_of(name: str) -> str:
    return info(name).get("category", "other")

def classify(value: float, name: str | None = None, lo=None, hi=None,
             clo=None, chi=None) -> tuple[str, str]:
    b = info(name) if name else {}
    lo = b.get("reference_low") if lo is None else lo
    hi = b.get("reference_high") if hi is None else hi
    clo = b.get("critical_low") if clo is None else clo
    chi = b.get("critical_high") if chi is None else chi
    if lo is None and hi is None:
        return "unknown", ""
    if chi is not None and value >= chi:
        return "critical", "high"
    if clo is not None and value <= clo:
        return "critical", "low"
    if hi is not None and value > hi:
        return ("borderline" if (value - hi) / hi <= BORDER else "abnormal"), "high"
    if lo is not None and value < lo:
        return ("borderline" if lo and (lo - value) / lo <= BORDER else "abnormal"), "low"
    return "normal", ""
