"""Report ingestion: PDF/text → validated biomarker rows. Also CSV bulk import."""
from __future__ import annotations
import io, re
from datetime import datetime
import pandas as pd
import catalog, db

_MAX = {"Sodium": 200, "Potassium": 10, "Calcium": 20, "Fasting Glucose": 1500,
        "HbA1c": 25, "Creatinine": 30, "ALT": 5000, "AST": 5000,
        "Platelets": 2000, "WBC Count": 200, "Hemoglobin": 25}
_NOISE = re.compile(r"(pin\s*code|phone|mobile|tel|fax|mrn|uhid|reg(?:istration)?\s*no|www\.|http|@|address|road|street|nagar|tamil\s*nadu)", re.I)
_NUM = r"[<>]?\s*(\d{1,6}(?:\.\d{1,3})?)"

def pdf_text(data: bytes) -> str:
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(data)) as p:
            return "\n".join((pg.extract_text() or "") for pg in p.pages)
    except Exception:
        return ""

def find_date(text: str):
    for pat in (r"(?:collect|sample|report|reg)\w*\s*(?:date|on)?\s*[:\-]?\s*(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4})",
                r"(\d{4}-\d{2}-\d{2})", r"(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{4})"):
        m = re.search(pat, text, re.I)
        if m:
            try:
                return pd.to_datetime(m.group(1), dayfirst=not re.match(r"\d{4}", m.group(1))).to_pydatetime()
            except Exception:
                pass
    return None

def parse_text(text: str) -> list[dict]:
    found: dict[str, dict] = {}
    keys = sorted(catalog._alias_map(), key=len, reverse=True)
    pats = [(k, re.compile(r"(?<![a-z0-9])" + r"[^a-z0-9]+".join(map(re.escape, k.split())) + r"(?![a-z0-9])", re.I)) for k in keys if len(k) > 1]
    for line in text.splitlines():
        if not line.strip() or _NOISE.search(line): continue
        for k, rx in pats:
            m = rx.search(line)
            if not m: continue
            name = catalog._alias_map()[k]
            if name in found: break
            n = re.search(_NUM, line[m.end():])
            if not n: continue
            v = float(n.group(1))
            if v > _MAX.get(name, 100000): continue
            found[name] = {"biomarker": name, "value": v, "unit": catalog.info(name).get("unit", "")}
            break
    return list(found.values())

_MHL_MARKERS = re.compile(r"(micro\s*health|\bMHL\b|microhealthcare\.com)", re.I)


def is_mhl_report(text: str) -> bool:
    """True if the PDF text contains MHL branding/lab identifiers."""
    return bool(text and _MHL_MARKERS.search(text))


def from_pdf(data: bytes, name: str = "") -> tuple[list[dict], datetime | None, str]:
    text = pdf_text(data) if name.lower().endswith(".pdf") else data.decode("utf-8", "ignore")
    return parse_text(text), find_date(text), text

def import_long_csv(df: pd.DataFrame) -> tuple[int, int]:
    cols = {c.lower(): c for c in df.columns}
    need = [cols.get(k) for k in ("mrno", "record_date", "parameter_name", "parameter_value")]
    if None in need:
        raise ValueError("CSV needs columns: Mrno, Record_Date, PARAMETER_NAME, PARAMETER_VALUE")
    saved = skipped = 0
    for pid, g in df.groupby(need[0]):
        rows = []
        for _, r in g.iterrows():
            n = catalog.canonical(str(r[need[2]]))
            v = pd.to_numeric(re.sub(r"^[<>]", "", str(r[need[3]]).strip()), errors="coerce")
            if n is None or pd.isna(v) or pd.isna(pd.to_datetime(r[need[1]], errors="coerce")):
                skipped += 1; continue
            rows.append({"biomarker": n, "value": v, "date": r[need[1]]})
        saved += db.save_readings(str(pid), rows, "csv")
    return saved, skipped

_WIDE = {"fasting_glucose_mg_dL": "Fasting Glucose", "hba1c_percent": "HbA1c",
         "fasting_insulin_uIU_mL": "Fasting Insulin", "total_cholesterol_mg_dL": "Total Cholesterol",
         "ldl_cholesterol_mg_dL": "LDL Cholesterol", "hdl_cholesterol_mg_dL": "HDL Cholesterol",
         "triglycerides_mg_dL": "Triglycerides"}

def import_wide_csv(df: pd.DataFrame) -> int:
    n = 0
    for pid, g in df.groupby("patient_id"):
        db.upsert_patient(str(pid), glucose_status=g["glucose_status"].iloc[0] if "glucose_status" in g else None)
        rows = [{"biomarker": b, "value": r[c], "date": r["visit_date"]} for _, r in g.iterrows() for c, b in _WIDE.items() if c in g]
        n += db.save_readings(str(pid), rows, "csv")
    return n
