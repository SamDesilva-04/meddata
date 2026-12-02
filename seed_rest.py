"""Seed the remaining catalog biomarkers for MRN1 so the Pulse Wall is full."""
import db, datetime as dt

PID = "MRN1"
dates = [(2026, 3, 1), (2026, 6, 15), (2026, 9, 20)]

# (biomarker, [v1, v2, v3], unit) — realistic values, mostly normal
extra = [
    # cardiac
    ("Troponin I",      [0.01, 0.01, 0.02], "ng/mL"),
    ("BNP",             [45,   52,   58],   "pg/mL"),
    ("CK (Total)",      [120,  135,  142],  "U/L"),
    # CBC
    ("RBC Count",       [4.8,  4.7,  4.6],  "x10^6/uL"),
    ("MCV",             [88,   87,   86],   "fL"),
    ("MCH",             [29,   28,   28],   "pg"),
    # Inflammation
    ("ESR",             [12,   15,   18],   "mm/hr"),
    # Liver
    ("ALP",             [78,   82,   88],   "U/L"),
    ("Albumin",         [4.4,  4.3,  4.2],  "g/dL"),
    ("Total Bilirubin", [0.8,  0.9,  1.0],  "mg/dL"),
    ("Total Protein",   [7.2,  7.1,  7.0],  "g/dL"),
    # Metabolic
    ("Random Glucose",  [162,  158,  170],  "mg/dL"),
    # Nutrition
    ("Folate",          [8.2,  7.6,  7.0],  "ng/mL"),
    ("Serum Iron",      [95,   88,   82],   "ug/dL"),
    ("TIBC",            [320,  335,  348],  "ug/dL"),
    # Thyroid
    ("Free T4",         [1.2,  1.3,  1.1],  "ng/dL"),
    ("T3 (Total)",      [120,  115,  108],  "ng/dL"),
    ("T4 (Total)",      [8.5,  8.2,  7.8],  "ug/dL"),
]

total = 0
for name, vals, unit in extra:
    rows = [{"biomarker": name, "value": v, "unit": unit, "date": dt.date(y, m, d).isoformat()}
            for (y, m, d), v in zip(dates, vals)]
    n = db.save_readings(PID, rows, source="demo")
    total += n
    print(f"  +{n:>2}  {name}")

dis = db._rows("SELECT DISTINCT biomarker FROM readings WHERE patient_id=? ORDER BY biomarker", (PID,))
print(f"\nSeeded {total} more readings. {PID} now has {len(dis)} distinct biomarkers.")
