# -*- coding: utf-8 -*-
"""Почётная грамота ЭКОГРАД — красивый наградной бланк А4 (портрет, 300 dpi).
Декоративная рамка с угловыми виньетками, логотип, медаль-печать, подпись директора.
Выход на каждого награждаемого: .png + .pdf + .docx (картинка во весь лист)."""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = "/Users/mac/Desktop/eco"
OUT  = os.path.join(ROOT, "Грамоты"); os.makedirs(OUT, exist_ok=True)
LOGO = os.path.join(ROOT, "price-analytics/logo/ecograd-full.png")

# --- целевой размер плакетки, портрет @300dpi ---
DPI = 300
PXMM = DPI / 25.4                     # пикселей на мм
PAGE_W_MM, PAGE_H_MM = 150, 210       # 15 × 21 см  (меняется под любой формат)
OUT_W = round(PAGE_W_MM * PXMM)       # целевые пиксели @300dpi
OUT_H = round(PAGE_H_MM * PXMM)
# Дизайн рисуется в опорном разрешении (ширина 2480) под нужное соотношение сторон,
# затем масштабируется в целевой размер — так вёрстка одинаково аккуратна при любом формате.
W = 2480
H = round(W * PAGE_H_MM / PAGE_W_MM)

# --- палитра (в тон логотипу) ---
CREAM      = (252, 251, 245)
GREEN_DARK = (13, 92, 66)
GREEN      = (17, 128, 92)
GREEN_SOFT = (150, 196, 176)
GOLD       = (170, 133, 58)
GOLD_SOFT  = (206, 178, 112)
INK        = (54, 58, 54)
GREY       = (120, 124, 120)

# --- шрифты (кириллица: Georgia / Times) ---
S = "/System/Library/Fonts/Supplemental/"
def F(name, size):
    return ImageFont.truetype(S + name, size)
GEO      = lambda s: F("Georgia.ttf", s)
GEO_B    = lambda s: F("Georgia Bold.ttf", s)
GEO_I    = lambda s: F("Georgia Italic.ttf", s)
GEO_BI   = lambda s: F("Georgia Bold Italic.ttf", s)

# ----------------- helpers -----------------
def text_w(d, s, f, tracking=0):
    if tracking == 0:
        return d.textlength(s, font=f)
    return sum(d.textlength(c, font=f) + tracking for c in s) - tracking

def draw_center(d, cx, y, s, f, fill, tracking=0, anchor_top=True):
    """Рисует строку по центру cx. y — верх (anchor_top) либо базовая линия сверху."""
    tw = text_w(d, s, f, tracking)
    x = cx - tw / 2
    if tracking == 0:
        d.text((x, y), s, font=f, fill=fill)
    else:
        for c in s:
            d.text((x, y), c, font=f, fill=fill)
            x += d.textlength(c, font=f) + tracking
    asc, desc = f.getmetrics()
    return asc + desc

def wrap(d, s, f, maxw):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def para_center(d, cx, y, s, f, fill, maxw, leading):
    for ln in wrap(d, s, f, maxw):
        tw = d.textlength(ln, font=f)
        d.text((cx - tw/2, y), ln, font=f, fill=fill)
        y += leading
    return y

# ----------------- декоративные элементы -----------------
def rounded(d, box, r, **kw):
    d.rounded_rectangle(box, radius=r, **kw)

def corner_flourish(d, x, y, sx, sy):
    """Угловая виньетка. (x,y) — внутренний угол; sx,sy = ±1 направление."""
    g = GREEN; go = GOLD
    # дуга-завиток
    for i, rr in enumerate((150, 108, 66)):
        col = g if i % 2 == 0 else go
        bb = [x - rr, y - rr, x + rr, y + rr]
        # выбираем четверть в зависимости от угла
        if sx > 0 and sy > 0:  start, end = 180, 270
        elif sx < 0 and sy > 0: start, end = 270, 360
        elif sx < 0 and sy < 0: start, end = 0, 90
        else:                   start, end = 90, 180
        d.arc(bb, start, end, fill=col, width=6 if i != 1 else 4)
    # три точки-бусины вдоль диагонали
    for k, rr in enumerate((196, 236, 276)):
        px = x + sx * rr * 0.66
        py = y + sy * rr * 0.66
        rad = 11 - k*2
        d.ellipse([px-rad, py-rad, px+rad, py+rad], fill=go if k == 1 else g)
    # маленький листок (эко-мотив)
    lx, ly = x + sx*70, y + sy*70
    leaf = [(lx, ly), (lx + sx*54, ly + sy*10), (lx + sx*16, ly + sy*54)]
    d.polygon(leaf, fill=GREEN_SOFT)
    d.line([(lx, ly), (lx + sx*30, ly + sy*30)], fill=GREEN_DARK, width=3)

def divider(d, cx, y, half=430):
    """Орнаментальная линия-разделитель с ромбом по центру."""
    d.line([(cx-half, y), (cx-36, y)], fill=GOLD, width=3)
    d.line([(cx+36, y), (cx+half, y)], fill=GOLD, width=3)
    # ромб
    s = 15
    d.polygon([(cx, y-s), (cx+s, y), (cx, y+s), (cx-s, y)], fill=GREEN)
    for sgn in (-1, 1):
        d.ellipse([cx+sgn*(half)-7, y-7, cx+sgn*(half)+7, y+7], fill=GREEN)
        d.ellipse([cx+sgn*40-5, y-5, cx+sgn*40+5, y+5], fill=GOLD)

def seal(size=440):
    """Медаль-печать: зубчатый медальон с лентой и листом."""
    s = size
    im = Image.new("RGBA", (s, s), (0,0,0,0))
    d = ImageDraw.Draw(im)
    cx = cy = s//2
    R = s*0.40
    # зубчатый (розеточный) внешний контур
    teeth = 44
    for i in range(teeth):
        a = 2*math.pi*i/teeth
        rr = R*1.06 if i % 2 == 0 else R*0.99
        x = cx + math.cos(a)*rr; y = cy + math.sin(a)*rr
        d.ellipse([x-9, y-9, x+9, y+9], fill=GREEN if i % 2 == 0 else GOLD_SOFT)
    d.ellipse([cx-R, cy-R, cx+R, cy+R], outline=GREEN, width=8)
    d.ellipse([cx-R*0.84, cy-R*0.84, cx+R*0.84, cy+R*0.84], outline=GOLD, width=4)
    d.ellipse([cx-R*0.74, cy-R*0.74, cx+R*0.74, cy+R*0.74], fill=(240,247,243,255), outline=GREEN, width=3)
    # лист-эмблема в центре
    lf = ImageFont.truetype(S+"Georgia Bold.ttf", int(R*0.9))
    txt = "ЭГ"
    tw = d.textlength(txt, font=lf); asc,desc = lf.getmetrics()
    d.text((cx-tw/2, cy-(asc+desc)/2 - R*0.06), txt, font=lf, fill=GREEN_DARK)
    small = ImageFont.truetype(S+"Georgia.ttf", int(R*0.16))
    st = "2026"
    stw = d.textlength(st, font=small)
    d.text((cx-stw/2, cy+R*0.34), st, font=small, fill=GOLD)
    # ленты снизу
    for sgn in (-1, 1):
        d.polygon([(cx+sgn*R*0.4, cy+R*0.9),(cx+sgn*R*0.75, cy+R*1.5),
                   (cx+sgn*R*0.45, cy+R*1.42),(cx+sgn*R*0.14, cy+R*1.02)],
                  fill=GREEN if sgn<0 else GREEN_DARK)
    return im

# ----------------- сборка грамоты -----------------
def build(recipient, position, body1, body2, director_post, director_name, city, date_line):
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    cx = W//2

    # лёгкий фон-виньетка по краям
    vign = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vign)
    vd.rectangle([0,0,W,H], fill=0)
    vd.rounded_rectangle([90,90,W-90,H-90], radius=60, fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(120))
    tint = Image.new("RGB", (W,H), (243, 246, 241))
    img = Image.composite(img, tint, vign)
    d = ImageDraw.Draw(img)

    # --- рамки ---
    m1 = 120
    rounded(d, [m1, m1, W-m1, H-m1], 46, outline=GREEN, width=9)
    m2 = 150
    rounded(d, [m2, m2, W-m2, H-m2], 34, outline=GOLD, width=3)
    m3 = 168
    rounded(d, [m3, m3, W-m3, H-m3], 26, outline=GREEN_SOFT, width=2)

    # угловые виньетки (по внутренней рамке)
    ci = m2 + 60
    corner_flourish(d, ci, ci, +1, +1)
    corner_flourish(d, W-ci, ci, -1, +1)
    corner_flourish(d, ci, H-ci, +1, -1)
    corner_flourish(d, W-ci, H-ci, -1, -1)

    # --- логотип ---
    logo = Image.open(LOGO).convert("RGBA")
    lw = 560
    lh = int(logo.height * lw / logo.width)
    logo = logo.resize((lw, lh), Image.LANCZOS)
    img.paste(logo, (cx - lw//2, 250), logo)
    d = ImageDraw.Draw(img)

    y = 250 + lh + 26
    draw_center(d, cx, y, "Общество с ограниченной ответственностью «Экоград»", GEO_I(40), GREY)
    y += 96

    # --- заголовок ---
    draw_center(d, cx, y, "ПОЧЁТНАЯ  ГРАМОТА", GEO_B(150), GREEN_DARK, tracking=14)
    y += 210
    divider(d, cx, y)
    y += 96

    # --- награждается ---
    draw_center(d, cx, y, "награждается", GEO_I(66), GOLD)
    y += 132

    # имя
    draw_center(d, cx, y, recipient, GEO_B(128), GREEN_DARK, tracking=2)
    y += 176
    if position:
        draw_center(d, cx, y, position, GEO_I(58), INK)
        y += 96

    # --- текст ---
    y += 20
    maxw = W - 2*430
    y = para_center(d, cx, y, body1, GEO(60), INK, maxw, 92)
    y += 46
    y = para_center(d, cx, y, body2, GEO(56), INK, maxw, 86)

    # --- печать (медаль) ---
    md = seal(460)
    sx = cx - md.width//2
    sy = (H - 860) - md.height//2
    img.paste(md, (sx, sy), md)
    d = ImageDraw.Draw(img)

    # --- подписи ---
    by = H - 560
    left_x  = m3 + 250
    right_x = W - m3 - 250
    half = 235
    # директор (слева)
    draw_center(d, left_x, by-96, director_post, GEO(44), GREY)
    d.line([(left_x-half, by), (left_x+half, by)], fill=INK, width=2)
    draw_center(d, left_x, by+18, director_name, GEO_I(52), INK)
    # город/дата (справа)
    draw_center(d, right_x, by-96, city, GEO(44), GREY)
    d.line([(right_x-half, by), (right_x+half, by)], fill=INK, width=2)
    draw_center(d, right_x, by+18, date_line, GEO_I(44), INK)

    return img

# ----------------- данные -----------------
BODY1 = ("за стабильно высокие результаты, упорство в работе и разумную "
         "инициативу, приносящую общему делу реальную пользу.")
BODY2 = ("Ваш вклад — это не разовый успех, а постоянство, на которое можно "
         "рассчитывать. Благодарим за профессионализм и желаем дальнейших "
         "достижений.")
DIRECTOR_POST = "Директор ООО «Экоград»"
DIRECTOR_NAME = "А. С. Щемелинин"
CITY = "г. Брянск"
DATE_LINE = "«___»  _________  2026 г."

RECIPIENTS = [
    ("Сковороднев Евгений", ""),
    ("Гурова Кристина", ""),
]

def slug(s):
    return s.replace(" ", "_")

def save_docx(png_path, docx_path):
    from docx import Document
    from docx.shared import Mm, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    doc = Document()
    sec = doc.sections[0]
    sec.page_width  = Mm(PAGE_W_MM); sec.page_height = Mm(PAGE_H_MM)
    sec.top_margin = Mm(0); sec.bottom_margin = Mm(0)
    sec.left_margin = Mm(0); sec.right_margin = Mm(0)
    sec.header_distance = Mm(0); sec.footer_distance = Mm(0)
    p = doc.paragraphs[0] if doc.paragraphs else doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE   # НЕ exact — иначе Word обрезает картинку в белый лист
    r = p.add_run(); r.font.size = Pt(1)
    r.add_picture(png_path, width=Mm(PAGE_W_MM - 2))   # чуть уже листа → гарантия одной страницы
    doc.save(docx_path)

for name, pos in RECIPIENTS:
    img = build(name, pos, BODY1, BODY2, DIRECTOR_POST, DIRECTOR_NAME, CITY, DATE_LINE)
    img = img.resize((OUT_W, OUT_H), Image.LANCZOS)   # опорный рендер → точный размер
    base = os.path.join(OUT, f"Грамота_{slug(name)}")
    png = base + ".png"
    img.save(png, "PNG", dpi=(DPI, DPI))
    img.convert("RGB").save(base + ".pdf", "PDF", resolution=DPI)
    try:
        save_docx(png, base + ".docx")
    except Exception as e:
        import traceback; traceback.print_exc()
        print("docx skip:", e)
    print("saved:", base + ".png / .pdf / .docx")

print("Готово. Папка:", OUT)
