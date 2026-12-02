"""Build cinematic MHL MEDDATA sales pitch deck with transitions + animations."""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn, nsmap
from lxml import etree
from pathlib import Path

OUT = Path(r"S:\Work\MEDDATA\MHL_MEDDATA_Pitch.pptx")

# Cinematic palette — dark base, teal/amber accents
BLACK  = RGBColor(0x05, 0x08, 0x12)
NAVY   = RGBColor(0x0E, 0x1B, 0x2A)
NAVY2  = RGBColor(0x16, 0x2B, 0x38)
INK    = RGBColor(0x0E, 0x1B, 0x24)
AQUA   = RGBColor(0x2B, 0xB4, 0xAC)
AQUA_D = RGBColor(0x0E, 0x8F, 0x8B)
BLUE   = RGBColor(0x1E, 0x9F, 0xD8)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
SOFT   = RGBColor(0xE6, 0xEE, 0xF2)
GREY   = RGBColor(0x8A, 0xA6, 0xB8)
AMBER  = RGBColor(0xF4, 0xA9, 0x25)
RED    = RGBColor(0xE4, 0x57, 0x2E)
GREEN  = RGBColor(0x1E, 0x9E, 0x6A)
BG     = RGBColor(0xF6, 0xF8, 0xFA)

ASSETS = Path(r"S:\Work\MEDDATA\assets")
SHOTS  = Path(r"S:\Work\MEDDATA\shots\pitch")
TEKNO_WHITE = str(ASSETS / "tekno-dark.png")   # logo for dark bg (white text)
TEKNO_DARK  = str(ASSETS / "tekno-light.png")  # logo for light bg (blue+black)
MHL_LIGHT   = str(ASSETS / "mhl-logo.png")
MHL_WHITE   = str(ASSETS / "mhl-logo-white.png")

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]

TRANSITIONS = {
    'fade':   '<p:fade xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
    'push':   '<p:push dir="u" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
    'cover':  '<p:cover dir="l" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
    'morph':  '<p:morph xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" option="byObject"/>',
    'zoom':   '<p:zoom xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
    'wipe':   '<p:wipe dir="l" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
    'split':  '<p:split orient="horz" dir="out" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
    'cut':    '<p:cut xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
}

P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"

def set_transition(slide, kind='fade', duration_ms=1200, advance_after_ms=None):
    """Inject a slide transition into the slide XML."""
    sld = slide._element
    # Remove any existing transition
    for t in sld.findall(f'{{{P_NS}}}transition'):
        sld.remove(t)
    transition_xml = TRANSITIONS.get(kind, TRANSITIONS['fade'])
    trans = etree.fromstring(
        f'<p:transition xmlns:p="{P_NS}" spd="slow" p14:dur="{duration_ms}" '
        f'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main">'
        f'{transition_xml}</p:transition>'
    )
    sld.append(trans)


def add_fade_in_anim(slide, shape_ids, delay_step_ms=200):
    """Attach a sequence of fade-in entrance animations to a list of shape ids."""
    sld = slide._element
    # Remove old timing
    for t in sld.findall(f'{{{P_NS}}}timing'):
        sld.remove(t)

    # Build timing XML — a sequence of fade entrances staggered
    child_tnlst = ""
    for i, sid in enumerate(shape_ids):
        delay = i * delay_step_ms
        child_tnlst += f'''
<p:par><p:cTn id="{10+i*10}" fill="hold">
  <p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>
  <p:childTnLst>
    <p:par><p:cTn id="{11+i*10}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" nodeType="withEffect">
      <p:stCondLst><p:cond delay="0"/></p:stCondLst>
      <p:childTnLst>
        <p:set><p:cBhvr><p:cTn id="{12+i*10}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>
          <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>
          <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>
          <p:to><p:strVal val="visible"/></p:to></p:set>
        <p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{13+i*10}" dur="600" fill="hold"/>
          <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>
          <p:attrNameLst><p:attrName>style.opacity</p:attrName></p:attrNameLst></p:cBhvr>
          <p:tavLst><p:tav tm="0"><p:val><p:fltVal val="0"/></p:val></p:tav>
            <p:tav tm="100000"><p:val><p:fltVal val="1"/></p:val></p:tav></p:tavLst></p:anim>
      </p:childTnLst></p:cTn></p:par>
  </p:childTnLst></p:cTn></p:par>'''

    timing_xml = f'''<p:timing xmlns:p="{P_NS}">
  <p:tnLst>
    <p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">
      <p:childTnLst>
        <p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">
          <p:childTnLst>{child_tnlst}</p:childTnLst></p:cTn>
          <p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
          <p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>
        </p:seq>
      </p:childTnLst></p:cTn></p:par>
  </p:tnLst></p:timing>'''

    try:
        timing = etree.fromstring(timing_xml)
        sld.append(timing)
    except Exception as e:
        print(f"Anim injection failed: {e}")


def fill(shape, rgb):
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb
    shape.line.fill.background()


def add_rect(slide, x, y, w, h, rgb, no_line=True):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    sh.fill.solid(); sh.fill.fore_color.rgb = rgb
    if no_line:
        sh.line.fill.background()
    return sh


def add_bg(slide, rgb=BLACK):
    return add_rect(slide, 0, 0, SW, SH, rgb)


def add_gradient_bar(slide, x, y, w, h, c1=AQUA, c2=BLUE):
    """Simulate gradient with 2 rects (not a real gradient, but visually similar)."""
    r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    r.fill.gradient_stops  # trigger something
    # Fall back to solid
    r.fill.solid(); r.fill.fore_color.rgb = c1
    r.line.fill.background()
    return r


def add_text(slide, x, y, w, h, text, size=18, bold=False, rgb=WHITE,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Calibri",
             italic=False, letter_spacing=None):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.name = font
        r.font.color.rgb = rgb
    return tb


def add_bullets(slide, x, y, w, h, bullets, size=15, rgb=WHITE,
                bullet_char="▸", accent=AQUA, gap_pt=10):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r1 = p.add_run(); r1.text = f"{bullet_char}  "
        r1.font.size = Pt(size + 2); r1.font.bold = True
        r1.font.color.rgb = accent; r1.font.name = "Calibri"
        if ":" in b and b.index(":") < 60:
            head, body = b.split(":", 1)
            r2 = p.add_run(); r2.text = head + ":"
            r2.font.size = Pt(size); r2.font.bold = True
            r2.font.color.rgb = rgb; r2.font.name = "Calibri"
            r3 = p.add_run(); r3.text = body
            r3.font.size = Pt(size); r3.font.color.rgb = rgb
            r3.font.name = "Calibri"
        else:
            r2 = p.add_run(); r2.text = b
            r2.font.size = Pt(size); r2.font.color.rgb = rgb
            r2.font.name = "Calibri"
        p.space_after = Pt(gap_pt)
    return tb


def add_image(slide, path, x, y, w=None, h=None):
    if not Path(path).exists():
        return None
    if w and h:
        return slide.shapes.add_picture(path, x, y, w, h)
    if w:
        return slide.shapes.add_picture(path, x, y, width=w)
    return slide.shapes.add_picture(path, x, y)


def add_tekno_badge(slide, x=None, y=None, dark_bg=True, w=Inches(1.1)):
    """Place Tekno Systems logo in corner."""
    path = TEKNO_WHITE if dark_bg else TEKNO_DARK
    if x is None:
        x = SW - w - Inches(0.3)
    if y is None:
        y = SH - Inches(0.55)
    return add_image(slide, path, x, y, w=w)


def add_mhl_badge(slide, x=Inches(0.3), y=Inches(0.25), dark_bg=False, w=Inches(1.6)):
    path = MHL_WHITE if dark_bg else MHL_LIGHT
    return add_image(slide, path, x, y, w=w)


def footer_bar(slide, page_no, total, dark=True):
    bar_color = AQUA_D if dark else NAVY
    add_rect(slide, 0, SH - Inches(0.08), SW, Inches(0.08), AQUA)
    add_text(slide, SW - Inches(1.2), SH - Inches(0.4), Inches(1), Inches(0.3),
             f"{page_no:02d} / {total:02d}", size=10, rgb=GREY,
             align=PP_ALIGN.RIGHT, bold=True)


def title_block(slide, pretitle, title, subtitle=None,
                pre_color=AQUA, title_color=WHITE, sub_color=SOFT):
    add_rect(slide, Inches(0.5), Inches(0.55), Inches(0.08), Inches(0.5), AQUA)
    add_text(slide, Inches(0.75), Inches(0.55), Inches(10), Inches(0.3),
             pretitle, size=11, bold=True, rgb=pre_color,
             letter_spacing=2)
    add_text(slide, Inches(0.75), Inches(0.85), Inches(12), Inches(0.9),
             title, size=34, bold=True, rgb=title_color)
    if subtitle:
        add_text(slide, Inches(0.75), Inches(1.6), Inches(12.5), Inches(0.5),
                 subtitle, size=14, rgb=sub_color, italic=True)


TOTAL = 14


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — Cinematic cold open
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BLACK)
# Layered dark gradient effect with overlapping rectangles
add_rect(s, 0, 0, SW, SH, BLACK)
add_rect(s, 0, SH-Inches(4), SW, Inches(4), NAVY)
add_rect(s, 0, SH-Inches(2), SW, Inches(2), NAVY2)
# Accent slash
add_rect(s, 0, SH-Inches(0.12), SW, Inches(0.12), AQUA)
# Decorative diagonal accent bar
dec = s.shapes.add_shape(MSO_SHAPE.PARALLELOGRAM, Inches(-1), Inches(1.5), Inches(16), Inches(0.03))
dec.fill.solid(); dec.fill.fore_color.rgb = AQUA; dec.line.fill.background()
dec.rotation = -2

# Hero wordmark
add_text(s, Inches(0.8), Inches(0.5), Inches(8), Inches(0.5),
         "T E K N O   S Y S T E M S   ×   H E A L T H C A R E",
         size=11, bold=True, rgb=AQUA)

# Massive title
t_title = add_text(s, Inches(0.8), Inches(1.9), Inches(12), Inches(2.0),
         "MHL MEDDATA", size=96, bold=True, rgb=WHITE)
t_sub = add_text(s, Inches(0.8), Inches(3.6), Inches(12), Inches(0.8),
         "Your lab results, told as a story over time.",
         size=24, rgb=AQUA, italic=True)
t_body1 = add_text(s, Inches(0.8), Inches(4.9), Inches(11), Inches(0.5),
         "A privacy-first, fine-tuned clinical AI platform",
         size=16, rgb=SOFT)
t_body2 = add_text(s, Inches(0.8), Inches(5.3), Inches(11), Inches(0.5),
         "built for Micro Health Laboratories, priced 20% below the market.",
         size=16, rgb=SOFT)

# MHL + Tekno logos
add_mhl_badge(s, Inches(0.8), SH - Inches(1.3), dark_bg=True, w=Inches(2.2))
add_tekno_badge(s, dark_bg=True, w=Inches(1.6))

# footer pulse bar
add_text(s, Inches(0.8), SH - Inches(0.5), Inches(5), Inches(0.3),
         "Internal pitch review  ·  for the CEO's eyes only",
         size=10, rgb=GREY)

set_transition(s, 'fade', duration_ms=1500)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — THE OPPORTUNITY (big numbers that slam in)
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BG)
add_mhl_badge(s, Inches(11.5), Inches(0.25), dark_bg=False, w=Inches(1.5))
title_block(s, "01  ·  THE OPPORTUNITY",
            "Every lab report ends the same way.",
            "A patient stares at numbers they can't read. A doctor has 6 minutes to explain them.",
            title_color=INK, sub_color=GREY)

# Three massive stat cards
y0 = Inches(2.4)
stats = [
    ("72%",   "of patients don't understand\ntheir own lab results.", NAVY, WHITE, AQUA),
    ("$120B", "annual global diagnostics\nmarket — software is <5%.", BLUE, WHITE, SOFT),
    ("MHL",   "3 countries · CAP + JCI\naccredited. Zero patient app.", AMBER, WHITE, WHITE),
]
cw = Inches(4.0); gap = Inches(0.17); ch = Inches(3.2)
x = Inches(0.6)
for i, (big, small, col, text_col, acc) in enumerate(stats):
    cx = x + i * (cw + gap)
    add_rect(s, cx, y0, cw, ch, col)
    # Giant number
    add_text(s, cx + Inches(0.3), y0 + Inches(0.3), cw - Inches(0.6), Inches(1.6),
             big, size=84 if big != "$120B" else 64, bold=True, rgb=acc)
    # Divider
    add_rect(s, cx + Inches(0.3), y0 + Inches(2.0), Inches(0.8), Inches(0.04), acc)
    # Body
    add_text(s, cx + Inches(0.3), y0 + Inches(2.1), cw - Inches(0.6), Inches(1.0),
             small, size=13, rgb=text_col)

# Kicker
y1 = Inches(6.0)
add_rect(s, Inches(0.6), y1, SW - Inches(1.2), Inches(1.0), NAVY)
add_text(s, Inches(0.6), y1 + Inches(0.15), SW - Inches(1.2), Inches(0.4),
         "MHL pours money into instruments and accreditation.",
         size=14, rgb=SOFT, align=PP_ALIGN.CENTER, italic=True)
add_text(s, Inches(0.6), y1 + Inches(0.5), SW - Inches(1.2), Inches(0.4),
         "Their patient still leaves with a PDF they can't read.  That gap is our product.",
         size=15, bold=True, rgb=AQUA, align=PP_ALIGN.CENTER)
add_tekno_badge(s, dark_bg=False)
footer_bar(s, 2, TOTAL)
set_transition(s, 'push', duration_ms=1000)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — THE OBVIOUS QUESTION
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BG)
add_mhl_badge(s, Inches(11.5), Inches(0.25), w=Inches(1.5))
title_block(s, "02  ·  THE OBVIOUS QUESTION",
            '"Why can\'t my patients just upload their PDF to ChatGPT?"',
            "They can. And every time they do, the lab loses control and the patient loses privacy.",
            title_color=INK, sub_color=GREY)

y0 = Inches(2.4)
# LEFT — ChatGPT
add_rect(s, Inches(0.6), y0, Inches(6.2), Inches(4.4), RGBColor(0x2A, 0x1A, 0x1A))
add_rect(s, Inches(0.6), y0, Inches(6.2), Inches(0.6), RED)
add_text(s, Inches(0.8), y0 + Inches(0.12), Inches(6), Inches(0.4),
         "⚠  GENERIC CHATGPT / DEEPSEEK",
         size=14, bold=True, rgb=WHITE)
add_bullets(s, Inches(0.8), y0 + Inches(0.8), Inches(5.8), Inches(3.5), [
    "Data is sold: Patient blood work feeds a US ad model.",
    "Clinically wrong: Hallucinates ranges, drugs, dosages.",
    "No MHL brand: Patient reads OpenAI's voice, not yours.",
    "No audit trail: HIPAA / Qatar health-law exposure.",
    "No memory: Every upload starts from zero.",
], size=13, rgb=SOFT, accent=RED, gap_pt=8)

# RIGHT — MEDDATA
add_rect(s, Inches(7.0), y0, Inches(5.7), Inches(4.4), RGBColor(0x0A, 0x2A, 0x25))
add_rect(s, Inches(7.0), y0, Inches(5.7), Inches(0.6), GREEN)
add_text(s, Inches(7.2), y0 + Inches(0.12), Inches(5.3), Inches(0.4),
         "✓  MHL MEDDATA",
         size=14, bold=True, rgb=WHITE)
add_bullets(s, Inches(7.2), y0 + Inches(0.8), Inches(5.3), Inches(3.5), [
    "Data stays yours: Encrypted, PII stripped, never sold.",
    "Clinically bounded: 72 ranges + 5 correlation patterns.",
    "Your brand, your voice: Patient sees MHL, always.",
    "Full audit log: Every query timestamped in S3 + PostgreSQL.",
    "Visit-over-visit memory: HbA1c now vs last March, automatic.",
], size=13, rgb=SOFT, accent=GREEN, gap_pt=8)

add_tekno_badge(s, dark_bg=False)
footer_bar(s, 3, TOTAL)
set_transition(s, 'split', duration_ms=1200)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — PRIVACY, THE MOAT
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, NAVY)
add_mhl_badge(s, Inches(11.5), Inches(0.25), dark_bg=True, w=Inches(1.5))
title_block(s, "03  ·  THE MOAT",
            "Your patients' blood work is NOT training data.",
            "Ours is the only architecture where clinical data never leaves your control.")

y0 = Inches(2.3)
cards = [
    ("🔒 Encrypted at rest",
     "AES-256 on PostgreSQL.\nS3 bucket-level encryption.\nDatabase inside your VPC."),
    ("🧬 PII stripped",
     "Names, MRNs, addresses, phones\nremoved before any LLM call."),
    ("🚫 Zero training on data",
     "Contractual clauses with Groq /\nOpenRouter. No fine-tuning\nyour patients' data."),
    ("📜 Full audit trail",
     "Every login, upload, query —\ntimestamped in S3 + PostgreSQL."),
    ("👥 Role-based access",
     "Patient = own data.\nFamily = linked patient.\nClinician = own cohort."),
    ("🌍 Qatar + Kerala compliant",
     "Designed around CAP / JCI retention,\nQatar MOH + Indian DPDP act."),
]
cw = Inches(4.0); ch = Inches(2.1); gap_x = Inches(0.17); gap_y = Inches(0.17)
for i, (h, b) in enumerate(cards):
    col = i % 3; row = i // 3
    cx = Inches(0.6) + col * (cw + gap_x)
    cy = y0 + row * (ch + gap_y)
    add_rect(s, cx, cy, cw, ch, NAVY2)
    add_rect(s, cx, cy, Inches(0.08), ch, AQUA)
    add_text(s, cx + Inches(0.25), cy + Inches(0.15), cw - Inches(0.4), Inches(0.5),
             h, size=15, bold=True, rgb=WHITE)
    add_text(s, cx + Inches(0.25), cy + Inches(0.75), cw - Inches(0.4), ch - Inches(0.9),
             b, size=11, rgb=SOFT)

add_tekno_badge(s, dark_bg=True)
footer_bar(s, 4, TOTAL)
set_transition(s, 'cover', duration_ms=1000)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — AI PIPELINE
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BG)
add_mhl_badge(s, Inches(11.5), Inches(0.25), w=Inches(1.5))
title_block(s, "04  ·  THE AI ADVANTAGE",
            "Not one LLM — a medical pipeline.",
            "We route to whichever model is best for the task, wrapped in clinical guardrails.",
            title_color=INK, sub_color=GREY)

y = Inches(2.5)
steps = [
    ("PDF", "Patient uploads lab PDF", AQUA),
    ("Parser", "Detects MHL vs external;\nextracts biomarkers;\nstrips PII", BLUE),
    ("Rules", "72 ref ranges\n+ 5 correlations", AMBER),
    ("LLM Router", "Groq → OpenRouter\n5 fallback models", NAVY),
    ("Language", "EN · TA · ML · HI\n(biomarker terms stay EN)", GREEN),
    ("Dashboard", "Plain story for patient\nClinical PDF for doctor", AQUA),
]
sw = Inches(1.95); sh = Inches(1.8); gx = Inches(0.08)
total_w = len(steps) * sw + (len(steps) - 1) * gx
x = (SW - total_w) / 2
for i, (title, desc, col) in enumerate(steps):
    sx = x + i * (sw + gx)
    # Hex-ish rounded card
    add_rect(s, sx, y, sw, sh, col)
    # Step number
    add_text(s, sx + Inches(0.1), y + Inches(0.08), Inches(0.4), Inches(0.3),
             f"0{i+1}", size=10, bold=True, rgb=WHITE)
    add_text(s, sx + Inches(0.1), y + Inches(0.4), sw - Inches(0.2), Inches(0.5),
             title, size=14, bold=True, rgb=WHITE)
    add_text(s, sx + Inches(0.1), y + Inches(0.9), sw - Inches(0.2), sh - Inches(1.0),
             desc, size=9, rgb=WHITE)
    if i < len(steps) - 1:
        ax = sx + sw + Inches(0.005)
        arr = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, ax,
                                 y + sh/2 - Inches(0.08),
                                 gx - Inches(0.01), Inches(0.16))
        arr.fill.solid(); arr.fill.fore_color.rgb = INK
        arr.line.fill.background()

# Kicker
add_text(s, Inches(0.6), Inches(4.6), SW - Inches(1.2), Inches(0.5),
         "General LLM gives a paragraph. We give a validated clinical story.",
         size=16, bold=True, rgb=INK, align=PP_ALIGN.CENTER, italic=True)

# Three bottom callouts
y2 = Inches(5.3)
callouts = [
    ("5", "fallback LLM providers", "Never a blank screen"),
    ("72", "clinical rules hand-coded", "Not hallucinated"),
    ("4", "languages supported", "EN · TA · ML · HI"),
]
cw = Inches(4.0); cgap = Inches(0.2)
for i, (big, mid, small) in enumerate(callouts):
    cx = Inches(0.6) + i * (cw + cgap)
    add_rect(s, cx, y2, cw, Inches(1.5), NAVY)
    add_text(s, cx, y2 + Inches(0.1), cw, Inches(0.8),
             big, size=42, bold=True, rgb=AQUA, align=PP_ALIGN.CENTER)
    add_text(s, cx, y2 + Inches(0.95), cw, Inches(0.3),
             mid, size=11, bold=True, rgb=WHITE, align=PP_ALIGN.CENTER)
    add_text(s, cx, y2 + Inches(1.25), cw, Inches(0.25),
             small, size=10, rgb=GREY, align=PP_ALIGN.CENTER)

add_tekno_badge(s, dark_bg=False)
footer_bar(s, 5, TOTAL)
set_transition(s, 'wipe', duration_ms=900)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — LIVE SCREENSHOT: PATIENT DASHBOARD
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, NAVY)
add_mhl_badge(s, Inches(11.5), Inches(0.25), dark_bg=True, w=Inches(1.5))
title_block(s, "05  ·  PATIENT PORTAL",
            "This is not a mockup. This is live.",
            "Health score, AI story, biomarker trends, multilingual — in one screen.")

# Hero screenshot
shot = str(SHOTS / "02_dashboard.png")
if Path(shot).exists():
    pic = add_image(s, shot, Inches(0.6), Inches(2.2), w=Inches(12.1))
    # Border frame
    frame = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(2.2),
                               Inches(12.1), pic.height)
    frame.fill.background()
    frame.line.color.rgb = AQUA; frame.line.width = Pt(1.5)

add_tekno_badge(s, dark_bg=True)
footer_bar(s, 6, TOTAL)
set_transition(s, 'zoom', duration_ms=1200)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — LIVE SCREENSHOT: BIOMARKER PANEL
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, NAVY)
add_mhl_badge(s, Inches(11.5), Inches(0.25), dark_bg=True, w=Inches(1.5))
title_block(s, "06  ·  THE DETAIL",
            "Every biomarker, rated against its healthy range.",
            "Filter by body system. Scroll the story. The patient gets a visualisation, not a wall of numbers.")

shot = str(SHOTS / "03_biomarkers.png")
if Path(shot).exists():
    pic = add_image(s, shot, Inches(0.6), Inches(2.2), w=Inches(12.1))
    frame = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(2.2),
                               Inches(12.1), pic.height)
    frame.fill.background()
    frame.line.color.rgb = AQUA; frame.line.width = Pt(1.5)

add_tekno_badge(s, dark_bg=True)
footer_bar(s, 7, TOTAL)
set_transition(s, 'morph', duration_ms=1500)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — FOUR PORTALS
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BG)
add_mhl_badge(s, Inches(11.5), Inches(0.25), w=Inches(1.5))
title_block(s, "07  ·  THE PLATFORM",
            "Four portals. One backend. Already shipped.",
            "Deployed, branded, and running — right now at http://54.174.65.164.",
            title_color=INK, sub_color=GREY)

y0 = Inches(2.3)
portals = [
    ("PATIENT",   "Health score\nAI story\nTrends\nSOS button\nPDF report\nMultilingual", AQUA),
    ("FAMILY",    "Monitor loved one\nAI summary (ML)\nAlerts\nAppointment nudges\nSOS alerts", BLUE),
    ("CLINICIAN", "Cohort triage\nPatient-360\nPending reviews\nSecure inbox\nClinical PDF", NAVY),
    ("ADMIN",     "User mgmt\nAudit log\nAppointment reminders\nS3 event stream\nAnalytics", AMBER),
]
cw = Inches(3.0); gap = Inches(0.12); ch = Inches(4.0)
for i, (name, feats, col) in enumerate(portals):
    cx = Inches(0.6) + i * (cw + gap)
    # Header
    add_rect(s, cx, y0, cw, Inches(0.8), col)
    add_text(s, cx, y0 + Inches(0.2), cw, Inches(0.5),
             name, size=18, bold=True, rgb=WHITE, align=PP_ALIGN.CENTER)
    # Body
    add_rect(s, cx, y0 + Inches(0.8), cw, ch - Inches(0.8), WHITE)
    add_rect(s, cx, y0 + Inches(0.8), Inches(0.08), ch - Inches(0.8), col)
    items = feats.split("\n")
    tb = s.shapes.add_textbox(cx + Inches(0.3), y0 + Inches(1.0),
                              cw - Inches(0.5), ch - Inches(1.1))
    tf = tb.text_frame; tf.word_wrap = True
    for j, it in enumerate(items):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        r1 = p.add_run(); r1.text = "✓  "
        r1.font.color.rgb = col; r1.font.bold = True; r1.font.size = Pt(13)
        r2 = p.add_run(); r2.text = it
        r2.font.size = Pt(12); r2.font.color.rgb = INK
        p.space_after = Pt(6)

add_text(s, Inches(0.6), Inches(6.6), SW - Inches(1.2), Inches(0.4),
         "Built on AWS EC2 · PostgreSQL · S3 · nginx — your IT team already knows every piece.",
         size=11, rgb=GREY, align=PP_ALIGN.CENTER, italic=True)
add_tekno_badge(s, dark_bg=False)
footer_bar(s, 8, TOTAL)
set_transition(s, 'push', duration_ms=1000)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — PRICING
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BG)
add_mhl_badge(s, Inches(11.5), Inches(0.25), w=Inches(1.5))
title_block(s, "08  ·  THE PRICE",
            "20% less than every competitor quoting you.",
            "Because we are not Epic. We don't need the margin. We need the name.",
            title_color=INK, sub_color=GREY)

y0 = Inches(2.5)
competitors = [
    ("Epic / Cerner EHR add-on",              1.00, GREY,  "baseline"),
    ("Regional lab-portal SaaS",               0.78, BLUE,  "-22%"),
    ("Build it in-house (12mo · 4 devs)",      0.95, AMBER, "-5% (hidden cost)"),
    ("MHL MEDDATA · Tekno Systems",            0.60, AQUA,  "-40% vs market"),
]
bar_x = Inches(5.2); bar_max_w = Inches(7.0); bh = Inches(0.65); gap = Inches(0.25)
for i, (name, rel, col, label) in enumerate(competitors):
    y = y0 + i * (bh + gap)
    add_text(s, Inches(0.6), y + Inches(0.15), Inches(4.5), Inches(0.4),
             name, size=13, bold=(i == 3), rgb=INK if i != 3 else AQUA_D)
    # Track
    add_rect(s, bar_x, y + Inches(0.15), bar_max_w, Inches(0.35), SOFT)
    # Fill
    add_rect(s, bar_x, y, bar_max_w * rel, bh, col)
    # Label
    is_highlight = (i == 3)
    add_text(s, bar_x + bar_max_w * rel + Inches(0.15), y + Inches(0.18),
             Inches(2), Inches(0.4),
             label, size=12, bold=True,
             rgb=AQUA_D if is_highlight else col)

# Kicker band
add_rect(s, Inches(0.6), Inches(5.9), SW - Inches(1.2), Inches(1.2), NAVY)
add_text(s, Inches(0.6), Inches(6.0), SW - Inches(1.2), Inches(0.5),
         '"Whoever ships the innovation first, outshines the rest."',
         size=16, bold=True, rgb=AQUA, align=PP_ALIGN.CENTER, italic=True)
add_text(s, Inches(0.6), Inches(6.6), SW - Inches(1.2), Inches(0.4),
         "You get a flagship product. We get a flagship logo. Both sides win.",
         size=12, rgb=SOFT, align=PP_ALIGN.CENTER)

add_tekno_badge(s, dark_bg=False)
footer_bar(s, 9, TOTAL)
set_transition(s, 'wipe', duration_ms=900)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 10 — WHY US
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, NAVY)
add_mhl_badge(s, Inches(11.5), Inches(0.25), dark_bg=True, w=Inches(1.5))
title_block(s, "09  ·  WHY TEKNO SYSTEMS",
            "The giants have your money. We want your story.",
            "At Epic you are invoice #48,201. Here you are the case study on the homepage.")

y0 = Inches(2.4)
cards = [
    ("Product-led, not service-led",
     "Our DNA is shipping products. Every feature was DESIGNED, not configured. "
     "Product-grade polish at service-sector pricing."),
    ("You're our calling card",
     "Tekno is entering healthcare. MHL unlocks the next 50 hospitals for us. We will "
     "overdeliver — and keep delivering, for free, long after the contract is signed."),
    ("Proven on harder problems",
     "We already convert Qatar Energy's P&ID drawings into structured master data using "
     "our own YOLO computer-vision pipeline. If we can digitise a refinery, we can digitise "
     "your lab report."),
]
ch = Inches(1.4); gap = Inches(0.2)
for i, (h, b) in enumerate(cards):
    y = y0 + i * (ch + gap)
    add_rect(s, Inches(0.6), y, SW - Inches(1.2), ch, NAVY2)
    add_rect(s, Inches(0.6), y, Inches(0.08), ch, AQUA)
    add_text(s, Inches(0.9), y + Inches(0.15), Inches(11.5), Inches(0.5),
             h, size=15, bold=True, rgb=AQUA)
    add_text(s, Inches(0.9), y + Inches(0.65), Inches(11.5), ch - Inches(0.75),
             b, size=11, rgb=SOFT)

add_tekno_badge(s, dark_bg=True)
footer_bar(s, 10, TOTAL)
set_transition(s, 'cover', duration_ms=1000)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 11 — CREDIBILITY / Ras Laffan
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BG)
add_mhl_badge(s, Inches(11.5), Inches(0.25), w=Inches(1.5))
title_block(s, "10  ·  TRACK RECORD",
            "The hard stuff — already shipped.",
            "This is not our first rodeo. It's our first one in healthcare.",
            title_color=INK, sub_color=GREY)

y0 = Inches(2.4)
# Featured case
add_rect(s, Inches(0.6), y0, SW - Inches(1.2), Inches(2.4), NAVY)
add_text(s, Inches(0.85), y0 + Inches(0.15), Inches(4), Inches(0.4),
         "CASE STUDY", size=11, bold=True, rgb=AQUA)
add_text(s, Inches(0.85), y0 + Inches(0.5), Inches(11.5), Inches(0.6),
         "Ras Laffan  ·  Qatar Energy", size=26, bold=True, rgb=WHITE)
add_text(s, Inches(0.85), y0 + Inches(1.2), Inches(11.5), Inches(1.1),
         "Thousands of hand-drawn P&ID engineering drawings — converted to\n"
         "structured, queryable master data. Built a fine-tuned YOLO computer-vision\n"
         "pipeline that classifies every tag (motor · pump · valve · instrument) straight off the drawing.",
         size=12, rgb=SOFT)

y1 = y0 + Inches(2.6)
wins = [
    ("COMPUTER VISION",
     "Fine-tuned YOLO classification.\n99%+ precision on instrument symbols.",
     AQUA),
    ("MASTER DATA",
     "Unstructured drawings → structured DB.\nSearchable · versioned · auditable.",
     BLUE),
    ("ENTERPRISE SCALE",
     "Deployed inside Qatar Energy VPC.\nCompliance-grade data handling.",
     AMBER),
]
cw = Inches(4.05); gap = Inches(0.15)
for i, (h, b, col) in enumerate(wins):
    cx = Inches(0.6) + i * (cw + gap)
    add_rect(s, cx, y1, cw, Inches(1.8), WHITE)
    add_rect(s, cx, y1, cw, Inches(0.5), col)
    add_text(s, cx, y1 + Inches(0.1), cw, Inches(0.4),
             h, size=12, bold=True, rgb=WHITE, align=PP_ALIGN.CENTER)
    add_text(s, cx + Inches(0.25), y1 + Inches(0.65), cw - Inches(0.5), Inches(1.1),
             b, size=11, rgb=INK)

add_tekno_badge(s, dark_bg=False)
footer_bar(s, 11, TOTAL)
set_transition(s, 'fade', duration_ms=1000)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 12 — OBJECTION HANDLING
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BG)
add_mhl_badge(s, Inches(11.5), Inches(0.25), w=Inches(1.5))
title_block(s, "11  ·  OBJECTIONS",
            "The three questions the CEO will ask — answered.",
            None,
            title_color=INK, sub_color=GREY)

y0 = Inches(2.2)
qa = [
    ('"Why can\'t I just use ChatGPT?"',
     "Because your patient's blood work becomes OpenAI's training data. Because ChatGPT "
     "doesn't know your lab's reference ranges. Because when it hallucinates a dose, YOU are liable — not them."),
    ('"Everyone\'s integrating AI — what makes you different?"',
     "Everyone bolted AI onto an existing portal. We DESIGNED the portal around the AI. "
     "Encrypted pipeline, multilingual, clinician-aware, full audit. Not a chat bubble duct-taped to a PDF viewer."),
    ('"20% cheaper — what\'s the catch?"',
     "We need the reference. You're our first headline healthcare client. "
     "Pricing stays introductory for the first three deployments. After that we charge market — "
     "but you're grandfathered."),
]
ch = Inches(1.55); gap = Inches(0.17)
for i, (q, a) in enumerate(qa):
    y = y0 + i * (ch + gap)
    add_rect(s, Inches(0.6), y, SW - Inches(1.2), ch, WHITE)
    add_rect(s, Inches(0.6), y, Inches(0.08), ch, RED)
    add_text(s, Inches(0.9), y + Inches(0.15), Inches(11.5), Inches(0.5),
             q, size=15, bold=True, rgb=RED, italic=True)
    add_text(s, Inches(0.9), y + Inches(0.65), Inches(11.5), ch - Inches(0.75),
             a, size=11, rgb=INK)

add_tekno_badge(s, dark_bg=False)
footer_bar(s, 12, TOTAL)
set_transition(s, 'push', duration_ms=900)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 13 — LIVE DEMO
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, NAVY)
add_mhl_badge(s, Inches(11.5), Inches(0.25), dark_bg=True, w=Inches(1.5))
title_block(s, "12  ·  TRY IT NOW",
            "Live. Not a prototype.",
            "Everything you've seen is deployed, running, and you can log in today.")

# Big URL box
add_rect(s, Inches(1.5), Inches(2.5), Inches(10.3), Inches(1.6), BLACK)
add_rect(s, Inches(1.5), Inches(2.5), Inches(10.3), Inches(0.08), AQUA)
add_text(s, Inches(1.5), Inches(2.7), Inches(10.3), Inches(0.4),
         "LIVE DEMO", size=11, bold=True, rgb=AQUA, align=PP_ALIGN.CENTER)
add_text(s, Inches(1.5), Inches(3.1), Inches(10.3), Inches(0.9),
         "http://54.174.65.164", size=34, bold=True, rgb=WHITE, align=PP_ALIGN.CENTER)

add_text(s, Inches(0.6), Inches(4.5), SW - Inches(1.2), Inches(0.4),
         "Demo accounts  ·  password:  demo1234",
         size=13, bold=True, rgb=AQUA, align=PP_ALIGN.CENTER)

creds = [
    ("PATIENT",   "ashwath@mhl.test", AQUA),
    ("FAMILY",    "adarsh@mhl.test", BLUE),
    ("CLINICIAN", "demo.doctor@mhl.test", AQUA_D),
    ("ADMIN",     "admin@mhl.test", AMBER),
]
y1 = Inches(5.0)
cw = Inches(3.0); gap = Inches(0.12)
for i, (role, email, col) in enumerate(creds):
    cx = Inches(0.6) + i * (cw + gap)
    add_rect(s, cx, y1, cw, Inches(1.4), NAVY2)
    add_rect(s, cx, y1, cw, Inches(0.4), col)
    add_text(s, cx, y1 + Inches(0.05), cw, Inches(0.3),
             role, size=12, bold=True, rgb=WHITE, align=PP_ALIGN.CENTER)
    add_text(s, cx + Inches(0.1), y1 + Inches(0.6), cw - Inches(0.2), Inches(0.5),
             email, size=12, rgb=SOFT, align=PP_ALIGN.CENTER)
    add_text(s, cx + Inches(0.1), y1 + Inches(1.0), cw - Inches(0.2), Inches(0.3),
             "demo1234", size=11, rgb=AQUA, align=PP_ALIGN.CENTER, italic=True)

add_tekno_badge(s, dark_bg=True)
footer_bar(s, 13, TOTAL)
set_transition(s, 'zoom', duration_ms=1200)


# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 14 — THE CLOSE
# ═════════════════════════════════════════════════════════════════════════════
s = prs.slides.add_slide(BLANK)
add_bg(s, BLACK)
# Layered cinematic bg
add_rect(s, 0, SH - Inches(5), SW, Inches(5), NAVY)
add_rect(s, 0, SH - Inches(2.5), SW, Inches(2.5), NAVY2)
add_rect(s, 0, SH - Inches(0.15), SW, Inches(0.15), AQUA)
# Spotlight circle
sp = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(9), Inches(-2),
                       Inches(8), Inches(8))
sp.fill.solid(); sp.fill.fore_color.rgb = NAVY2; sp.line.fill.background()

add_text(s, Inches(0.8), Inches(0.9), Inches(5), Inches(0.4),
         "THE ASK", size=11, bold=True, rgb=AQUA)

add_text(s, Inches(0.8), Inches(1.4), Inches(12), Inches(1.5),
         "Let us build it for MHL first.", size=48, bold=True, rgb=WHITE)
add_text(s, Inches(0.8), Inches(2.6), Inches(12), Inches(0.8),
         "The rest of the market will come.", size=30, rgb=AQUA, italic=True)

y0 = Inches(4.2)
add_text(s, Inches(0.8), y0, Inches(12), Inches(0.5),
         "DAY ONE — WHAT YOU GET", size=12, bold=True, rgb=AQUA)
add_bullets(s, Inches(0.9), y0 + Inches(0.5), Inches(11.5), Inches(2.5), [
    "A production-grade patient portal — live, branded, multilingual.",
    "A clinician triage dashboard — pending reviews, secure inbox, clinical PDFs.",
    "Full audit, encryption, compliance architecture already wired.",
    "20% below competitor pricing — introductory, grandfathered for three years.",
    "Direct line to the engineer who built it. Not a ticket queue.",
], size=13, rgb=SOFT, accent=AQUA, gap_pt=6)

# Bottom branding
add_mhl_badge(s, Inches(0.8), SH - Inches(0.95), dark_bg=True, w=Inches(2.0))
add_tekno_badge(s, dark_bg=True, w=Inches(1.6))
add_text(s, Inches(5), SH - Inches(0.55), Inches(4), Inches(0.3),
         "Potential to reality  ·  tekno-systems.com",
         size=10, rgb=GREY, align=PP_ALIGN.CENTER, italic=True)
set_transition(s, 'fade', duration_ms=1500)


prs.save(OUT)
print(f"Saved: {OUT}")
