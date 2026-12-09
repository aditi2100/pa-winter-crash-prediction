#!/usr/bin/env python3
"""Build an editable, data-driven PowerPoint project presentation."""

from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "docs/model-metrics.json").read_text())
OUT = ROOT / "docs/winter-crash-prediction-slides.pptx"

SW, SH = 13.333, 7.5
C = {
    "paper": "F7F8F5",
    "white": "FFFFFF",
    "navy": "152B3D",
    "ink": "1C3344",
    "muted": "5E7180",
    "line": "DCE4E6",
    "blue": "337D9A",
    "ice": "E8F2F4",
    "teal": "48A89A",
    "teal_light": "E4F3EE",
    "coral": "D77561",
    "coral_light": "F8EBE6",
    "gold": "D5A445",
    "gold_light": "F8F1DF",
    "slate": "A8B9C1",
    "darkblue": "24445A",
}
FONT = "Aptos"


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value)


def box(slide, x, y, w, h, fill, *, radius=True, line=None):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background() if line is None else None
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(1)
    if radius:
        shape.adjustments[0] = 0.12
    return shape


def text(slide, value, x, y, w, h, *, size=16, color=None, bold=False,
         align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, margin=0,
         font=FONT, italic=False):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    p = frame.paragraphs[0]
    p.alignment = align
    p.space_after = Pt(0)
    run = p.add_run()
    run.text = value
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color or C["ink"])
    return shape


def line(slide, x1, y1, x2, y2, color=None, width=1.5):
    shape = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    shape.line.color.rgb = rgb(color or C["line"])
    shape.line.width = Pt(width)
    return shape


def circle(slide, x, y, d, fill, *, line_color=None):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line_color:
        shape.line.color.rgb = rgb(line_color)
    else:
        shape.line.fill.background()
    return shape


def base(title, eyebrow, n, *, bg=None, title_size=30):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(bg or C["paper"])
    text(slide, "CMPSC 441  /  FALL 2026", 0.62, 0.28, 4.3, 0.24,
         size=9, color=C["blue"], bold=True)
    text(slide, eyebrow.upper(), 0.64, 0.78, 10.8, 0.25,
         size=9, color=C["teal"], bold=True)
    text(slide, title, 0.62, 1.10, 12.0, 0.6,
         size=title_size, color=C["navy"], bold=True)
    line(slide, 0.64, 7.08, 12.67, 7.08, C["line"], 0.8)
    text(slide, "WINTER CRASH SEVERITY  ·  PENNSYLVANIA", 0.64, 7.17, 7.8, 0.15,
         size=8, color=C["muted"])
    text(slide, f"{n:02d}", 12.1, 7.14, 0.55, 0.18,
         size=9, color=C["muted"], align=PP_ALIGN.RIGHT)
    return slide


def metric_card(slide, x, y, w, value, label, tint=C["ice"], accent=C["blue"]):
    box(slide, x, y, w, 1.18, tint)
    text(slide, value, x + 0.18, y + 0.15, w - 0.36, 0.48,
         size=27, color=accent, bold=True)
    text(slide, label, x + 0.18, y + 0.73, w - 0.36, 0.27,
         size=11, color=C["muted"])


def card(slide, x, y, w, h, heading, body, *, accent=None, fill=None,
         heading_size=17, body_size=13):
    box(slide, x, y, w, h, fill or C["white"], line=C["line"])
    if accent:
        box(slide, x, y, 0.07, h, accent, radius=False)
    text(slide, heading, x + 0.22, y + 0.18, w - 0.42, 0.36,
         size=heading_size, color=C["navy"], bold=True)
    text(slide, body, x + 0.22, y + 0.66, w - 0.42, h - 0.79,
         size=body_size, color=C["muted"])


def bar(slide, x, y, w, value, maximum, fill, label, value_label):
    text(slide, label, x, y, 2.15, 0.26, size=12, color=C["ink"], bold=True)
    box(slide, x + 2.35, y + 0.03, w - 3.2, 0.22, C["line"])
    box(slide, x + 2.35, y + 0.03, max(0.03, (w - 3.2) * value / maximum),
        0.22, fill)
    text(slide, value_label, x + w - 0.78, y - 0.02, 0.78, 0.28,
         size=12, color=C["navy"], bold=True, align=PP_ALIGN.RIGHT)


prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)
prs.core_properties.title = "Winter Crash Severity Risk in Pennsylvania"
prs.core_properties.subject = "CMPSC 441 undergraduate AI project"
prs.core_properties.author = "CMPSC 441 project group"
prs.core_properties.keywords = "Pennsylvania, winter crashes, AI, logistic regression"

# 1 — A strong, quiet opening.
s = prs.slides.add_slide(prs.slide_layouts[6])
s.background.fill.solid()
s.background.fill.fore_color.rgb = rgb(C["paper"])
circle(s, 9.55, 0.88, 3.45, C["ice"])
circle(s, 10.20, 1.52, 2.15, C["teal_light"])
circle(s, 10.83, 2.14, 0.90, C["teal"])
text(s, "CMPSC 441  /  FALL 2026", 0.82, 0.62, 4.7, 0.25,
     size=10, color=C["blue"], bold=True)
text(s, "WINTER SAFETY  ·  PENNSYLVANIA", 0.84, 1.55, 6.5, 0.3,
     size=11, color=C["teal"], bold=True)
text(s, "Can AI spot\nsevere winter\ncrash outcomes?", 0.8, 2.02, 8.5, 2.5,
     size=34, color=C["navy"], bold=True)
text(s, "A data-driven study of reported crashes — and a careful look at what prediction really means.", 0.84, 4.72, 7.2, 0.74,
     size=17, color=C["muted"])
box(s, 0.84, 5.92, 3.65, 0.58, C["navy"])
text(s, "GROUP MEMBERS: ADD NAMES", 1.05, 6.09, 3.25, 0.18,
     size=9, color=C["white"], bold=True)
text(s, "A CLASSROOM MODEL, NOT A ROAD-SAFETY ALERT SYSTEM", 0.84, 6.82,
     7.6, 0.2, size=8, color=C["muted"])
text(s, "01", 12.1, 7.14, 0.55, 0.18, size=9, color=C["muted"], align=PP_ALIGN.RIGHT)

# 2 — Explain the actual prediction task first.
s = base("The first question is: predict what?", "01  /  Problem framing", 2)
text(s, "Two questions sound similar.\nOnly one is answerable with this dataset.", 0.72, 1.92, 4.3, 1.13,
     size=23, color=C["navy"], bold=True)
box(s, 0.72, 3.48, 4.30, 1.15, C["coral_light"])
text(s, "CRASH OCCURRENCE", 0.96, 3.68, 3.6, 0.25,
     size=11, color=C["coral"], bold=True)
text(s, "Will a crash happen here?", 0.96, 4.02, 3.8, 0.36,
     size=17, color=C["navy"], bold=True)
text(s, "Needs crash-free road-time + traffic exposure.", 0.96, 4.43, 3.8, 0.22,
     size=10, color=C["muted"])
box(s, 0.72, 4.91, 4.30, 1.15, C["teal_light"])
text(s, "CRASH SEVERITY  ·  THIS PROJECT", 0.96, 5.11, 3.8, 0.25,
     size=11, color=C["teal"], bold=True)
text(s, "Given a crash, was it severe?", 0.96, 5.45, 3.8, 0.36,
     size=17, color=C["navy"], bold=True)
text(s, "Learn from reported crash records.", 0.96, 5.86, 3.8, 0.22,
     size=10, color=C["muted"])
box(s, 5.62, 2.05, 6.92, 4.0, C["white"], line=C["line"])
text(s, "THE MODEL'S ACTUAL QUESTION", 5.96, 2.42, 5.9, 0.24,
     size=10, color=C["blue"], bold=True)
text(s, "For a reported crash in winter,\nwhich outcome class is more likely?", 5.95, 2.95, 5.8, 1.0,
     size=23, color=C["navy"], bold=True)
line(s, 5.96, 4.30, 12.14, 4.30, C["line"])
text(s, "INPUT", 5.98, 4.65, 1.5, 0.25, size=10, color=C["muted"], bold=True)
text(s, "Month · county · weather · road condition · lighting", 5.98, 4.99,
     5.85, 0.47, size=14, color=C["ink"])
text(s, "OUTPUT", 5.98, 5.55, 1.5, 0.25, size=10, color=C["muted"], bold=True)
text(s, "Other outcome  /  Severe outcome", 5.98, 5.87, 5.85, 0.3,
     size=15, color=C["teal"], bold=True)

# 3 — Data lineage and scale.
s = base("A statewide record of reported crashes", "02  /  The dataset", 3)
metric_card(s, 0.72, 1.94, 3.62, "190,906", "crash records · 2019–2024", C["ice"], C["blue"])
metric_card(s, 4.59, 1.94, 3.62, "6 years", "annual records in this release", C["teal_light"], C["teal"])
metric_card(s, 8.46, 1.94, 3.62, "PA-wide", "point-location crash data", C["gold_light"], C["gold"])
text(s, "WHERE IT COMES FROM", 0.78, 3.58, 4.0, 0.25,
     size=10, color=C["blue"], bold=True)
steps = [
    ("01", "Police crash reports", "Submitted to PennDOT"),
    ("02", "Public crash extract", "Privacy-protected records"),
    ("03", "DVRPC catalog", "Feature service used here"),
]
for i, (n, h, b) in enumerate(steps):
    x = 0.78 + i * 4.05
    circle(s, x, 4.16, 0.52, C["navy"] if i == 0 else C["blue"] if i == 1 else C["teal"])
    text(s, n, x, 4.32, 0.52, 0.12, size=9, color=C["white"], bold=True, align=PP_ALIGN.CENTER)
    text(s, h, x, 4.95, 3.38, 0.29, size=16, color=C["navy"], bold=True)
    text(s, b, x, 5.37, 3.45, 0.26, size=12, color=C["muted"])
    if i < 2:
        line(s, x + 0.68, 4.42, x + 3.72, 4.42, C["line"], 2)
box(s, 0.77, 6.15, 11.73, 0.48, C["gold_light"])
text(s, "A crash table is not an exposure table: it contains crashes, not all trips or crash-free road-hours.",
     1.00, 6.29, 11.3, 0.17, size=11, color=C["ink"], bold=True)

# 4 — Label engineering and imbalance.
s = base("Turn the data into a clear question", "02  /  Winter subset & labels", 4)
box(s, 0.72, 2.0, 5.54, 3.98, C["white"], line=C["line"])
text(s, "WINTER FILTER", 1.02, 2.31, 2.2, 0.25,
     size=10, color=C["blue"], bold=True)
text(s, "November  →  March", 1.02, 2.78, 4.8, 0.58,
     size=27, color=C["navy"], bold=True)
text(s, "Includes the cold-weather season across the year boundary.", 1.02, 3.48,
     4.8, 0.42, size=13, color=C["muted"])
line(s, 1.02, 4.12, 5.93, 4.12, C["line"])
text(s, "LABEL FROM MAXIMUM SEVERITY", 1.02, 4.39, 3.75, 0.23,
     size=10, color=C["blue"], bold=True)
box(s, 1.02, 4.82, 2.16, 0.76, C["teal_light"])
text(s, "1 / 2", 1.20, 4.99, 1.8, 0.25, size=20, color=C["teal"], bold=True)
text(s, "Fatal / serious", 3.43, 4.96, 2.25, 0.27, size=14, color=C["ink"], bold=True)
text(s, "Severe class", 3.43, 5.25, 2.25, 0.22, size=11, color=C["muted"])
text(s, "Codes 0 / 3 / 4 = comparison class. Ambiguous or unknown outcomes are excluded.",
     1.02, 5.78, 4.85, 0.32, size=10, color=C["muted"])
box(s, 6.65, 2.0, 5.88, 3.98, C["navy"])
text(s, "THE IMBALANCE TO BEAT", 7.01, 2.37, 3.5, 0.24,
     size=10, color="A8DCD8", bold=True)
text(s, "443", 7.02, 2.85, 2.18, 0.82, size=44, color=C["white"], bold=True)
text(s, "severe outcomes", 7.03, 3.75, 2.8, 0.25, size=13, color="D4E1E7")
text(s, "of 10,886 held-out winter crashes", 7.03, 4.15, 4.2, 0.26,
     size=12, color="D4E1E7")
text(s, "4.1%", 10.41, 2.95, 1.50, 0.54, size=29, color="A8DCD8", bold=True)
text(s, "severe class", 10.41, 3.52, 1.55, 0.24, size=10, color="D4E1E7")
line(s, 7.04, 4.77, 12.08, 4.77, "3E5A6D")
text(s, "A model can look “accurate” by never finding a severe case.", 7.03, 5.08,
     4.9, 0.46, size=14, color=C["white"], bold=True)
text(s, "That is why we compare recall, precision & balanced accuracy.", 7.03, 5.62,
     4.9, 0.27, size=11, color="D4E1E7")

# 5 — Method.
s = base("A fair test: learn from the past, test on the future", "03  /  Method", 5)
box(s, 0.76, 2.05, 5.07, 3.88, C["ice"])
text(s, "TRAIN", 1.10, 2.38, 1.6, 0.26, size=10, color=C["blue"], bold=True)
text(s, "2019–2023", 1.10, 2.82, 3.95, 0.55, size=30, color=C["navy"], bold=True)
text(s, "56,065 winter crashes", 1.10, 3.55, 3.95, 0.32, size=17, color=C["ink"], bold=True)
text(s, "Severe: 2,344   ·   Other: 53,721", 1.10, 4.02, 3.95, 0.25,
     size=12, color=C["muted"])
box(s, 6.25, 2.05, 5.07, 3.88, C["teal_light"])
text(s, "HELD-OUT TEST", 6.61, 2.38, 2.5, 0.26, size=10, color=C["teal"], bold=True)
text(s, "2024", 6.61, 2.82, 3.95, 0.55, size=30, color=C["navy"], bold=True)
text(s, "10,886 winter crashes", 6.61, 3.55, 3.95, 0.32, size=17, color=C["ink"], bold=True)
text(s, "Severe: 443   ·   Other: 10,443", 6.61, 4.02, 3.95, 0.25,
     size=12, color=C["muted"])
circle(s, 5.66, 3.50, 0.58, C["navy"])
text(s, "→", 5.66, 3.64, 0.58, 0.22, size=16, color=C["white"], bold=True, align=PP_ALIGN.CENTER)
text(s, "Inside each model pipeline", 0.82, 6.18, 2.8, 0.28, size=11, color=C["blue"], bold=True)
text(s, "Missing values imputed  ·  categories one-hot encoded  ·  month encoded cyclically  ·  severity excluded from inputs",
     3.28, 6.16, 9.0, 0.46, size=11, color=C["muted"])

# 6 — Three college-level algorithms.
s = base("Three models. Three different lessons.", "03  /  AI techniques", 6)
models = [
    ("01", "Majority baseline", "A sanity check", "Predict the most common class every time.", C["blue"], C["ice"]),
    ("02", "Logistic regression", "A linear classifier", "Weighted feature contributions produce a class score.", C["teal"], C["teal_light"]),
    ("03", "Shallow decision tree", "A rule learner", "Readable yes/no splits; depth capped at 5.", C["coral"], C["coral_light"]),
]
for i, (n, name, tag, body, accent, tint) in enumerate(models):
    x = 0.77 + i * 4.18
    box(s, x, 2.17, 3.80, 3.85, C["white"], line=C["line"])
    circle(s, x + 0.25, 2.48, 0.58, tint)
    text(s, n, x + 0.25, 2.68, 0.58, 0.15, size=10, color=accent, bold=True, align=PP_ALIGN.CENTER)
    text(s, tag.upper(), x + 0.25, 3.32, 3.2, 0.24, size=9, color=accent, bold=True)
    text(s, name, x + 0.25, 3.77, 3.28, 0.70, size=20, color=C["navy"], bold=True)
    text(s, body, x + 0.25, 4.72, 3.15, 0.77, size=13, color=C["muted"])
box(s, 0.80, 6.22, 11.7, 0.42, C["gold_light"])
text(s, "Logistic regression and the tree use balanced class weights to pay attention to rare severe outcomes.",
     1.02, 6.34, 11.15, 0.17, size=11, color=C["ink"], bold=True)

# 7 — Confusion matrix with readable counts.
s = base("Recall rose — false alarms rose too", "04  /  Results · 2024 test set", 7)
text(s, "What happened when the model flagged a crash as severe?", 0.78, 1.86,
     8.2, 0.3, size=14, color=C["muted"])
for i, (name, counts, accent, tint, key) in enumerate([
    ("Majority baseline", (10443, 0, 443, 0), C["blue"], C["ice"], "majority_baseline"),
    ("Logistic regression", (6113, 4330, 170, 273), C["teal"], C["teal_light"], "logistic_regression"),
    ("Decision tree", (6663, 3780, 201, 242), C["coral"], C["coral_light"], "decision_tree"),
]):
    x = 0.78 + i * 4.15
    box(s, x, 2.38, 3.78, 3.55, C["white"], line=C["line"])
    text(s, name, x + 0.22, 2.62, 3.3, 0.38, size=16, color=C["navy"], bold=True)
    text(s, "ACTUAL", x + 1.12, 3.11, 2.27, 0.17, size=8, color=C["muted"], align=PP_ALIGN.CENTER, bold=True)
    text(s, "OTHER", x + 1.15, 3.36, 0.98, 0.17, size=8, color=C["muted"], align=PP_ALIGN.CENTER)
    text(s, "SEVERE", x + 2.23, 3.36, 0.98, 0.17, size=8, color=C["muted"], align=PP_ALIGN.CENTER)
    text(s, "PRED.\nOTHER", x + 0.25, 3.76, 0.70, 0.42, size=8, color=C["muted"], bold=True)
    text(s, "PRED.\nSEVERE", x + 0.25, 4.48, 0.70, 0.42, size=8, color=C["muted"], bold=True)
    cells = [
        (x + 1.12, 3.68, counts[0], C["ice"], C["navy"]),
        (x + 2.22, 3.68, counts[2], C["coral_light"], C["coral"]),
        (x + 1.12, 4.42, counts[1], C["gold_light"], C["ink"]),
        (x + 2.22, 4.42, counts[3], tint, accent),
    ]
    for cx, cy, value, fill, fg in cells:
        box(s, cx, cy, 1.03, 0.62, fill, radius=False)
        text(s, f"{value:,}", cx, cy + 0.20, 1.03, 0.20, size=13, color=fg, bold=True, align=PP_ALIGN.CENTER)
    recall = METRICS["metrics"][key]["recall_severe"]
    text(s, f"Severe cases caught: {recall:.1%}", x + 0.23, 5.33, 3.35, 0.26,
         size=11, color=accent, bold=True)
box(s, 0.80, 6.18, 11.72, 0.45, C["coral_light"])
text(s, "Logistic regression found 273 of 443 severe cases — and also flagged 4,330 non-severe crashes.",
     1.02, 6.31, 11.12, 0.16, size=11, color=C["ink"], bold=True)

# 8 — Evaluation metrics.
s = base("Accuracy alone tells the wrong story", "04  /  Results · metrics", 8)
text(s, "2024 temporal holdout · 10,886 winter crashes", 0.81, 1.87,
     6.2, 0.25, size=12, color=C["muted"])
text(s, "BALANCED ACCURACY", 0.84, 2.43, 2.9, 0.23, size=9, color=C["blue"], bold=True)
text(s, "Gives both classes equal weight", 0.84, 2.78, 3.1, 0.32, size=14, color=C["navy"], bold=True)
for i, (name, key, color) in enumerate([
    ("Majority", "majority_baseline", C["blue"]),
    ("Logistic", "logistic_regression", C["teal"]),
    ("Tree", "decision_tree", C["coral"]),
]):
    bar(s, 0.84, 3.48 + i * 0.67, 5.75, METRICS["metrics"][key]["balanced_accuracy"],
        1, color, name, f'{METRICS["metrics"][key]["balanced_accuracy"]:.3f}')
box(s, 7.17, 2.37, 5.13, 3.49, C["navy"])
text(s, "LOGISTIC REGRESSION", 7.51, 2.73, 3.5, 0.22, size=9, color="A8DCD8", bold=True)
text(s, "0.601", 7.48, 3.09, 2.4, 0.7, size=38, color=C["white"], bold=True)
text(s, "balanced accuracy", 7.51, 3.88, 2.8, 0.25, size=12, color="D4E1E7")
line(s, 7.50, 4.43, 11.94, 4.43, "3E5A6D")
text(s, "61.6%", 7.51, 4.76, 1.7, 0.39, size=22, color="A8DCD8", bold=True)
text(s, "severe recall", 9.28, 4.82, 2.2, 0.23, size=12, color="D4E1E7")
text(s, "5.9%", 7.51, 5.28, 1.7, 0.35, size=18, color="F3B19F", bold=True)
text(s, "severe precision", 9.28, 5.32, 2.4, 0.23, size=12, color="D4E1E7")
text(s, "Class-balanced scores are not calibrated probabilities.", 0.88, 6.34,
     10.7, 0.24, size=11, color=C["muted"], italic=True)

# 9 — Sober interpretation and limitations.
s = base("A useful class project — not a safety system", "05  /  Interpretation", 9)
card(s, 0.78, 2.05, 3.77, 2.60, "What the models learned",
     "Both learned models beat the baseline on balanced accuracy and find more severe cases.", accent=C["teal"])
card(s, 4.79, 2.05, 3.77, 2.60, "What they cost",
     "Low precision means many non-severe crashes are flagged. The score is not a calibrated probability.", accent=C["coral"])
card(s, 8.80, 2.05, 3.77, 2.60, "What data cannot tell us",
     "No crash-free exposure, traffic volume, causal effect, or future road-segment risk.", accent=C["gold"])
box(s, 0.79, 5.11, 11.78, 1.17, C["ice"])
text(s, "NEXT: ADD EXPOSURE + VALIDATE", 1.06, 5.36, 3.1, 0.22, size=10, color=C["blue"], bold=True)
text(s, "Traffic volume · weather at crash time · more years/regions · uncertainty & fairness review",
     4.05, 5.31, 7.95, 0.45, size=13, color=C["navy"])
text(s, "Takeaway: define the question honestly, compare to a baseline, and make error trade-offs visible.",
     0.83, 6.54, 11.5, 0.24, size=12, color=C["ink"], bold=True)

# 10 — Demo and references.
s = base("From classroom model to live demo", "06  /  Wrap-up & sources", 10)
box(s, 0.81, 2.00, 5.18, 3.88, C["navy"])
text(s, "TRY IT", 1.18, 2.42, 2.3, 0.25, size=10, color="A8DCD8", bold=True)
text(s, "Explore a scenario.\nSee the score.\nInspect the trade-off.", 1.15, 2.93, 4.35, 1.45,
     size=25, color=C["white"], bold=True)
text(s, "Live demo", 1.18, 4.78, 3.8, 0.29, size=15, color="A8DCD8", bold=True)
text(s, "aditi2100.github.io/pa-winter-crash-prediction", 1.18, 5.20,
     4.35, 0.34, size=10, color=C["white"])
text(s, "Source code + report", 1.18, 5.57, 3.8, 0.26, size=12, color="D4E1E7", bold=True)
text(s, "GROUP MEMBERS: ADD NAMES BEFORE PRESENTING", 1.15, 6.53, 4.4, 0.18,
     size=8, color="D4E1E7", bold=True)
text(s, "SOURCES", 6.65, 2.08, 2.1, 0.23, size=10, color=C["blue"], bold=True)
text(s, "DVRPC Data Catalog", 6.65, 2.52, 4.2, 0.29, size=16, color=C["navy"], bold=True)
text(s, "Pennsylvania Crash Data 2019–2024 (points)", 6.65, 2.91, 5.4, 0.4,
     size=12, color=C["muted"])
text(s, "catalog.dvrpc.org/dataset/pennsylvania-crash-data-2019-2024-points",
     6.65, 3.40, 5.4, 0.43, size=9, color=C["blue"])
line(s, 6.65, 4.02, 12.15, 4.02, C["line"])
text(s, "PennDOT Crash Data Dictionary", 6.65, 4.30, 4.8, 0.29,
     size=16, color=C["navy"], bold=True)
text(s, "Severity and condition code definitions", 6.65, 4.69, 5.0, 0.3,
     size=12, color=C["muted"])
text(s, "gis.penndot.pa.gov/gishub/crashZip/Crash_Data_Dictionary_2026.pdf",
     6.65, 5.12, 5.45, 0.46, size=9, color=C["blue"])
text(s, "Question: What would make this model more useful — and what new data would it need?",
     6.65, 6.22, 5.55, 0.48, size=12, color=C["ink"], bold=True)

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUT)
print(f"Wrote {OUT} ({len(prs.slides)} slides)")
