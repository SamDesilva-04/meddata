"""Branded PDF report (reportlab)."""
from __future__ import annotations
import io, re
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
import analytics, config
from config import BRAND as B, STATE

def _clean(t: str) -> str:
    t = re.sub(r"[^\x00-ɏ–—•]", "", t)
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)

def build_pdf(pid: str, rows: list[dict], ai_text: str = "", title="Lab insights report") -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=26 * mm, bottomMargin=18 * mm)
    ss = getSampleStyleSheet()
    h = ParagraphStyle("h", parent=ss["Heading2"], textColor=colors.HexColor(B["ink"]), spaceBefore=10)
    body = ParagraphStyle("b", parent=ss["BodyText"], leading=14, textColor=colors.HexColor(B["ink"]))
    def deco(c, d):
        c.setFillColor(colors.HexColor(B["ink"])); c.rect(0, A4[1] - 18 * mm, A4[0], 18 * mm, stroke=0, fill=1)
        c.setFillColor(colors.HexColor(B["aqua"])); c.circle(20 * mm, A4[1] - 9 * mm, 3.2 * mm, stroke=0, fill=1)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 12)
        c.drawString(27 * mm, A4[1] - 10.5 * mm, config.ORG_NAME)
        c.setFont("Helvetica", 8); c.drawRightString(A4[0] - 18 * mm, A4[1] - 10.5 * mm, config.APP_NAME)
        c.setFillColor(colors.HexColor(B["ink_soft"])); c.setFont("Helvetica", 7)
        c.drawString(18 * mm, 10 * mm, config.DISCLAIMER); c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page}")
    s = [Paragraph(title, ParagraphStyle("t", parent=ss["Title"], alignment=0, textColor=colors.HexColor(B["ink"]))),
         Paragraph(f"Patient MRN <b>{_clean(pid)}</b> · generated {datetime.now():%d %b %Y} · "
                   f"health score <b>{analytics.health_score(rows)}/100</b> · overall risk <b>{analytics.overall_risk(rows)}</b>", body),
         Spacer(1, 6), Paragraph("Results", h)]
    data = [["Biomarker", "Latest", "Reference", "State", "Trend"]]
    for r in rows:
        rng = f"{'' if r['ref_low'] is None else r['ref_low']:}–{'' if r['ref_high'] is None else r['ref_high']:}"
        data.append([r["biomarker"], f"{r['latest']:g} {r['unit']}", rng, STATE[r["state"]]["label"], f"{r['change_pct']:+.0f}%"])
    t = Table(data, repeatRows=1, colWidths=[52 * mm, 32 * mm, 30 * mm, 28 * mm, 22 * mm])
    style = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(B["teal"])), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
             ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), .25, colors.HexColor(B["line"])),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(B["mist"])])]
    for i, r in enumerate(rows, 1):
        style.append(("TEXTCOLOR", (3, i), (3, i), colors.HexColor(STATE[r["state"]]["color"])))
    t.setStyle(TableStyle(style)); s.append(t)
    if ai_text:
        s.append(Paragraph("AI analysis (DeepSeek)", h))
        for ln in ai_text.splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("|---"): continue
            if ln.startswith("#"): s.append(Paragraph(_clean(ln.lstrip("# ")), h))
            elif ln.startswith("|"): s.append(Paragraph(_clean(" · ".join(c.strip() for c in ln.strip("|").split("|"))), body))
            else: s.append(Paragraph(("• " + _clean(ln.lstrip("-• "))) if ln.startswith(("-", "•")) else _clean(ln), body))
    doc.build(s, onFirstPage=deco, onLaterPages=deco)
    return buf.getvalue()
