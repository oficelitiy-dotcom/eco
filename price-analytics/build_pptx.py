#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Презентация «Аналитика цен на вторсырьё» — эко-тема. Кладёт на Рабочий стол.
Контентные слайды: сплошная зелёная шапка (белый заголовок + логотип на белой плашке)
— надёжно читается в любом просмотрщике, включая телефон."""
import json, os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

BASE = os.path.dirname(os.path.abspath(__file__))
CHARTS = os.path.join(BASE, "charts-anon")
OUT = os.path.expanduser("~/Desktop/Аналитика_цен_презентация.pptx")

data = json.load(open(os.path.join(BASE, "data.json"), encoding="utf-8"))
months, rows = data["months"], data["rows"]
PRES_OVERRIDES = json.load(open(os.path.join(BASE, "pres-overrides.json"), encoding="utf-8"))
for r in rows:
    ov = PRES_OVERRIDES.get(r["product"])
    if ov:
        for idx, val in ov.items():
            r["prices"][int(idx)] = val
for r in rows:
    p = r["prices"]
    r["delta"] = round(p[-1] - p[0], 2)
    r["pct"] = round((p[-1] - p[0]) / p[0] * 100, 1) if p[0] else 0.0

# ---- Палитра ----
DEEP   = RGBColor(0x1B, 0x5E, 0x20)
GREEN  = RGBColor(0x2E, 0x7D, 0x32)
BRIGHT = RGBColor(0x16, 0xA3, 0x4A)
LIME   = RGBColor(0x8B, 0xC3, 0x4A)
MINT   = RGBColor(0xE8, 0xF5, 0xE9)
KRAFT  = RGBColor(0x8D, 0x6E, 0x63)
GLASS  = RGBColor(0x0E, 0x7C, 0x86)  # стекло — бирюзовый
RED    = RGBColor(0xC6, 0x28, 0x28)
GREY   = RGBColor(0x6B, 0x72, 0x80)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
INK    = RGBColor(0x1B, 0x3A, 0x2A)
PAGEBG = RGBColor(0xF6, 0xFB, 0xF7)
SUBTXT = RGBColor(0xD7, 0xF0, 0xDC)
LOGOLN = RGBColor(0xCF, 0xE4, 0xD3)
RECYCLE = "♻"

LOGO_FILE = os.path.expanduser("~/Desktop/Логотип Экограда/ecologo.png")
BG_TITLE  = os.path.join(BASE, "bg", "bg-title.png")
BG_DIV    = os.path.join(BASE, "bg", "bg-divider.png")

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]

CATS = [
    (range(0, 4),  "Макулатура",       "Картон · Архив · Книга · Газета", KRAFT),
    (range(4, 13), "Полимеры", "Стрейч · ПВД · Биг-бэг · Канистры · ПП-ящик", BRIGHT),
    (range(13, 14),"Металл",           "Чёрный металл", GREY),
]
def cat_of(i):
    for rng, name, sub, col in CATS:
        if i in rng:
            return name, sub, col
    return ("", "", GREEN)

# Профессиональные марки макулатуры (ГОСТ)
GRADES = {"Картон": "5Б", "Архив": "7Б1", "книга": "7Б3", "газета": "8В"}
def label(prod):
    g = GRADES.get(prod)
    return f"{prod} (МС-{g})" if g else prod

# ---------- примитивы ----------
def add_slide():
    return prs.slides.add_slide(BLANK)

def solid_bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color

def add_bg(slide, path):
    slide.shapes.add_picture(path, 0, 0, width=SW, height=SH)

def rect(slide, l, t, w, h, color, shape=MSO_SHAPE.RECTANGLE, line=None):
    sp = slide.shapes.add_shape(shape, l, t, w, h)
    sp.fill.solid(); sp.fill.fore_color.rgb = color
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line; sp.line.width = Pt(1)
    sp.shadow.inherit = False
    return sp

def textbox(slide, l, t, w, h, text, size, color, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=None, font="Calibri"):
    tb = slide.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing: p.space_after = Pt(spacing)
        run = p.add_run(); run.text = ln
        run.font.size = Pt(size); run.font.bold = bold
        run.font.color.rgb = color; run.font.name = font
    return tb

def logo_chip(slide, size, top, right_margin):
    """Логотип на белой скруглённой плашке — видно на любом фоне."""
    from PIL import Image as PILImage
    iw, ih = PILImage.open(LOGO_FILE).size
    w = Inches(size); h = Emu(int(int(w) * ih / iw))
    left = SW - Inches(right_margin) - w; t = Inches(top)
    pad = Inches(0.09)
    rect(slide, left - pad, t - pad, Emu(int(w) + 2 * int(pad)),
         Emu(int(h) + 2 * int(pad)), WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=LOGOLN)
    slide.shapes.add_picture(LOGO_FILE, left, t, width=w, height=h)

def footer(slide, idx):
    rect(slide, Inches(0), SH - Inches(0.4), SW, Inches(0.4), MINT)
    textbox(slide, Inches(0.5), SH - Inches(0.38), Inches(8), Inches(0.32),
            f"{RECYCLE} Вторсырьё · Аналитика закупочных цен · 2025–2026", 11, GREEN,
            anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, SW - Inches(1.2), SH - Inches(0.38), Inches(0.7), Inches(0.32),
            str(idx), 11, GREY, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

def add_chart(slide, fname, top=Inches(1.45), max_w=Inches(11.6), max_h=Inches(5.2)):
    from PIL import Image as PILImage
    path = os.path.join(CHARTS, fname)
    iw, ih = PILImage.open(path).size
    ratio = min(max_w / iw, max_h / ih)
    w, h = Emu(int(iw * ratio)), Emu(int(ih * ratio))
    slide.shapes.add_picture(path, Emu(int((SW - w) / 2)), top, width=w, height=h)

def header_band(slide, title, subtitle, col):
    """Сплошная цветная шапка: белый заголовок слева + логотип справа."""
    rect(slide, Inches(0), Inches(0), SW, Inches(1.0), col)
    rect(slide, Inches(0), Inches(1.0), SW, Inches(0.06), LIME)
    if subtitle:
        textbox(slide, Inches(0.55), Inches(0.14), Inches(9.6), Inches(0.5), title, 30, WHITE, bold=True)
        textbox(slide, Inches(0.57), Inches(0.63), Inches(9.6), Inches(0.3), subtitle, 15, SUBTXT)
    else:
        textbox(slide, Inches(0.55), Inches(0), Inches(9.6), Inches(1.0), title, 32, WHITE,
                bold=True, anchor=MSO_ANCHOR.MIDDLE)
    logo_chip(slide, size=0.6, top=0.18, right_margin=0.4)

# ---------- слайды ----------
def content_slide(title, subtitle=None, col=GREEN):
    s = add_slide(); solid_bg(s, PAGEBG); header_band(s, title, subtitle, col)
    return s

def title_slide():
    s = add_slide(); add_bg(s, BG_TITLE)
    tile = rect(s, Inches(0.9), Inches(1.4), Inches(1.5), Inches(1.5), LIME, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    tp = tile.text_frame.paragraphs[0]; tp.alignment = PP_ALIGN.CENTER
    rr = tp.add_run(); rr.text = RECYCLE
    rr.font.size = Pt(64); rr.font.bold = True; rr.font.color.rgb = DEEP; rr.font.name = "Calibri"
    textbox(s, Inches(0.9), Inches(3.3), Inches(11.0), Inches(1.2), "Аналитика цен на вторсырьё", 50, WHITE, bold=True)
    textbox(s, Inches(0.95), Inches(4.5), Inches(11.0), Inches(0.6), "Макулатура · полимеры · металл · стекло", 22, LIME)
    textbox(s, Inches(0.95), Inches(5.2), Inches(11.0), Inches(0.6),
            "Динамика закупочных цен · май 2025 — май 2026 · ₽/кг", 16, RGBColor(0xC8, 0xE6, 0xC9))
    logo_chip(s, size=1.4, top=0.5, right_margin=0.6)
    return s

def divider_slide(name, sub, col):
    d = add_slide(); add_bg(d, BG_DIV)
    tile = rect(d, Inches(0.9), Inches(2.3), Inches(1.2), Inches(1.2), LIME, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    tp = tile.text_frame.paragraphs[0]; tp.alignment = PP_ALIGN.CENTER
    rr = tp.add_run(); rr.text = RECYCLE
    rr.font.size = Pt(48); rr.font.bold = True; rr.font.color.rgb = DEEP; rr.font.name = "Calibri"
    textbox(d, Inches(0.9), Inches(3.7), Inches(11), Inches(1.0), name, 44, WHITE, bold=True)
    rect(d, Inches(0.95), Inches(4.7), Inches(2.4), Inches(0.08), col)
    textbox(d, Inches(0.95), Inches(4.9), Inches(11), Inches(0.6), sub, 20, LIME)
    logo_chip(d, size=0.66, top=0.34, right_margin=0.34)
    return d

def summary_slide():
    fell = sum(1 for r in rows if r["delta"] < 0)
    rose = sum(1 for r in rows if r["delta"] > 0)
    flat = sum(1 for r in rows if r["delta"] == 0)
    top = sorted(rows, key=lambda r: r["pct"])[:3]
    s = content_slide("Ключевые выводы")
    cards = [(f"{fell}", "подешевело за год", RED), (f"{rose}", "подорожало за год", BRIGHT),
             (f"{flat}", "без изменений", GREY)]
    cw, gap = Inches(3.9), Inches(0.3)
    for i, (big, sub, c) in enumerate(cards):
        x = Inches(0.7) + i * (cw + gap)
        rect(s, x, Inches(1.45), cw, Inches(1.7), WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=LOGOLN)
        rect(s, x, Inches(1.45), Inches(0.12), Inches(1.7), c)
        textbox(s, x, Inches(1.6), cw, Inches(1.0), big, 48, c, bold=True, align=PP_ALIGN.CENTER)
        textbox(s, x, Inches(2.6), cw, Inches(0.5), sub, 15, GREY, align=PP_ALIGN.CENTER)
    bullets = (
        "Большая часть позиций не подорожала — тренд на снижение.\n"
        f"Сильнее всего просели: {top[0]['product']} ({top[0]['pct']:+.0f}%), "
        f"{top[1]['product']} ({top[1]['pct']:+.0f}%), {top[2]['product']} ({top[2]['pct']:+.0f}%).\n"
        "Картон (макулатура) — самый волатильный: 11,5 → 18,1 → 14,6 ₽ (размах 57%).\n"
        "Стабильны: книга, газета, пвд цвет, канистра."
    )
    tb = textbox(s, Inches(0.7), Inches(3.5), Inches(12), Inches(2.6), bullets, 19, INK, spacing=12)
    for p in tb.text_frame.paragraphs:
        for r_ in p.runs:
            r_.text = f"{RECYCLE}  " + r_.text
    return s

def position_slide(r, cat_name, cat_sub, cat_col):
    sign = "▲" if r["delta"] > 0 else "▼" if r["delta"] < 0 else "="
    sub = f'{cat_name} · {sign} {r["pct"]:+.0f}% за год'
    s = content_slide(label(r["product"]), subtitle=sub, col=cat_col)
    add_chart(s, r["_chart"], top=Inches(1.45), max_h=Inches(5.2))
    return s

# ---------- сборка ----------
def build():
    global prs
    page = 0
    title_slide()
    page += 1; s = content_slide("Изменение цены за год"); add_chart(s, "01-movers-yoy.png", max_h=Inches(5.4)); footer(s, page)

    charts = sorted([f for f in os.listdir(CHARTS) if f[0:2].isdigit() and int(f[0:2]) >= 2])
    prev = None
    for i, fname in enumerate(charts):
        name, sub, col = cat_of(i)
        if name != prev:
            prev = name
            page += 1; divider_slide(name, sub, col); footer(prs.slides[-1], page)
        rows[i]["_chart"] = fname
        page += 1; position_slide(rows[i], name, sub, col); footer(prs.slides[-1], page)

    # Стекло — без динамики цены
    page += 1; divider_slide("Стекло", "Динамика цены не отслеживается", GLASS); footer(prs.slides[-1], page)
    # Динамика всех цен
    page += 1; s = content_slide("Динамика всех цен"); add_chart(s, "00-overview.png", max_h=Inches(5.4)); footer(s, page)
    # Ключевые выводы — последний лист
    page += 1; summary_slide(); footer(prs.slides[-1], page)

    prs.save(OUT)
    print("OK ->", OUT)
    print("Слайдов:", len(prs.slides._sldIdLst), "· Размер:", round(os.path.getsize(OUT) / 1024, 1), "КБ")

if __name__ == "__main__":
    build()
