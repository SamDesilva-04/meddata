"""Add extra biomarker readings to MRN1 so Biomarker Trends looks rich."""
import db

PID = "MRN1"

# Extra biomarkers across 3 historical visits (same dates as existing seed:
# 2026-03-01, 2026-06-15, 2026-09-20). Values show a realistic story:
# some trending up, some down, some stable.
extra = [
    # metabolic / expanded
    ("Fasting Insulin",    [(2026, 3, 1, 14.2), (2026, 6, 15, 16.1), (2026, 9, 20, 17.8)], "uIU/mL"),
    # lipids
    ("Total Cholesterol",  [(2026, 3, 1, 220),  (2026, 6, 15, 212),  (2026, 9, 20, 205)], "mg/dL"),
    ("VLDL Cholesterol",   [(2026, 3, 1, 32),   (2026, 6, 15, 28),   (2026, 9, 20, 26)], "mg/dL"),
    # liver
    ("ALT",                [(2026, 3, 1, 38),   (2026, 6, 15, 42),   (2026, 9, 20, 46)], "U/L"),
    ("AST",                [(2026, 3, 1, 32),   (2026, 6, 15, 36),   (2026, 9, 20, 40)], "U/L"),
    ("GGT",                [(2026, 3, 1, 48),   (2026, 6, 15, 54),   (2026, 9, 20, 58)], "U/L"),
    # kidney
    ("BUN",                [(2026, 3, 1, 18),   (2026, 6, 15, 20),   (2026, 9, 20, 22)], "mg/dL"),
    ("Uric Acid",          [(2026, 3, 1, 5.9),  (2026, 6, 15, 6.3),  (2026, 9, 20, 6.8)], "mg/dL"),
    # thyroid
    ("TSH",                [(2026, 3, 1, 2.1),  (2026, 6, 15, 2.4),  (2026, 9, 20, 3.1)], "uIU/mL"),
    # CBC
    ("Hemoglobin",         [(2026, 3, 1, 14.2), (2026, 6, 15, 13.8), (2026, 9, 20, 13.5)], "g/dL"),
    ("Hematocrit",         [(2026, 3, 1, 42),   (2026, 6, 15, 41),   (2026, 9, 20, 40)], "%"),
    ("Platelets",          [(2026, 3, 1, 240),  (2026, 6, 15, 232),  (2026, 9, 20, 228)], "x10^3/uL"),
    ("WBC Count",          [(2026, 3, 1, 7.8),  (2026, 6, 15, 8.2),  (2026, 9, 20, 7.5)], "x10^3/uL"),
    # inflammation
    ("CRP",                [(2026, 3, 1, 3.2),  (2026, 6, 15, 4.1),  (2026, 9, 20, 5.0)], "mg/L"),
    # nutrition
    ("Vitamin D",          [(2026, 3, 1, 22),   (2026, 6, 15, 26),   (2026, 9, 20, 30)], "ng/mL"),
    ("Ferritin",           [(2026, 3, 1, 85),   (2026, 6, 15, 78),   (2026, 9, 20, 70)], "ng/mL"),
    # electrolyte
    ("Calcium",            [(2026, 3, 1, 9.6),  (2026, 6, 15, 9.5),  (2026, 9, 20, 9.4)], "mg/dL"),
    ("Sodium",             [(2026, 3, 1, 141),  (2026, 6, 15, 140),  (2026, 9, 20, 139)], "mmol/L"),
    ("Potassium",          [(2026, 3, 1, 4.3),  (2026, 6, 15, 4.5),  (2026, 9, 20, 4.4)], "mmol/L"),
]

import datetime as dt
total = 0
for name, series, unit in extra:
    rows = [{"biomarker": name, "value": v, "unit": unit, "date": dt.date(y, m, d).isoformat()}
            for (y, m, d, v) in series]
    n = db.save_readings(PID, rows, source="demo")
    total += n
    print(f"  +{n:>2}  {name}")

print(f"\nSeeded {total} additional readings for {PID}.")
print(f"Total distinct biomarkers now:")
dis = db._rows("SELECT DISTINCT biomarker FROM readings WHERE patient_id=? ORDER BY biomarker", (PID,))
print(f"  {len(dis)} biomarkers: {', '.join(r['biomarker'] for r in dis)}")
