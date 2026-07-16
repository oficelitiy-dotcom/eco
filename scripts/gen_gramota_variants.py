# -*- coding: utf-8 -*-
"""Почётная грамота ЭКОГРАД — 3 альтернативных макета, размер 21×30 см (300 dpi).
Вариант 2 «Зелёная шапка», Вариант 3 «Лавровый венок», Вариант 4 «Современный акцент».
На каждого награждаемого: .png + .pdf + .docx."""
import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = "/Users/mac/Desktop/eco"
OUT  = os.path.join(ROOT, "Грамоты", "Варианты"); os.makedirs(OUT, exist_ok=True)
LOGO_SQ   = os.path.join(ROOT, "price-analytics/logo/ecograd-full.png")   # квадратный цветной
LOGO_WHT  = os.path.join(ROOT, "price-analytics/logo/ecograd-dark.png")   # горизонтальный, белый вордмарк

DPI = 300
PXMM = DPI / 25.4
PAGE_W_MM, PAGE_H_MM = 210, 300
W, H = round(PAGE_W_MM * PXMM), round(PAGE_H_MM * PXMM)   # 2480 × 3543
CXP = W // 2

# ---- палитра ----
CREAM      = (252, 251, 245)
WHITE      = (255, 255, 255)
MINT       = (233, 244, 238)
GREEN_DARK = (13, 92, 66)
GREEN      = (17, 128, 92)
GREEN_SOFT = (150, 196, 176)
GOLD       = (170, 133, 58)
GOLD_SOFT  = (206, 178, 112)
INK        = (54, 58, 54)
GREY       = (120, 124, 120)

# ---- шрифты ----
S = "/System/Library/Fonts/Supplemental/"
def TT(name, size): return ImageFont.truetype(S + name, size)
GEO    = lambda s: TT("Georgia.ttf", s)
GEO_B  = lambda s: TT("Georgia Bold.ttf", s)
GEO_I  = lambda s: TT("Georgia Italic.ttf", s)
GEO_BI = lambda s: TT("Georgia Bold Italic.ttf", s)
AR     = lambda s: TT("Arial.ttf", s)
AR_B   = lambda s: TT("Arial Bold.ttf", s)
AR_BL  = lambda s: TT("Arial Black.ttf", s)

# ---- helpers ----
def tw(d, s, f, tr=0):
    if tr == 0: return d.textlength(s, font=f)
    return sum(d.textlength(c, font=f) + tr for c in s) - tr

def center(d, cx, y, s, f, fill, tr=0):
    x = cx - tw(d, s, f, tr) / 2
    if tr == 0:
        d.text((x, y), s, font=f, fill=fill)
    else:
        for c in s:
            d.text((x, y), c, font=f, fill=fill); x += d.textlength(c, font=f) + tr

def wrap(d, s, f, maxw):
    out, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else:
            if cur: out.append(cur)
            cur = w
    if cur: out.append(cur)
    return out

def para(d, cx, y, s, f, fill, maxw, lead):
    for ln in wrap(d, s, f, maxw):
        d.text((cx - d.textlength(ln, font=f)/2, y), ln, font=f, fill=fill); y += lead
    return y

def fit_logo(path, target_w):
    im = Image.open(path).convert("RGBA")
    h = round(im.height * target_w / im.width)
    return im.resize((target_w, h), Image.LANCZOS)

def crop_alpha(im):
    bb = im.getbbox()
    return im.crop(bb) if bb else im

def star(d, cx, cy, r, col, rot=-90):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r*0.42
        a = math.radians(rot + i*36)
        pts.append((cx + rr*math.cos(a), cy + rr*math.sin(a)))
    d.polygon(pts, fill=col)

# ---- медаль-печать (для вариантов 2) ----
def seal(size=440):
    s = size; im = Image.new("RGBA", (s, s), (0,0,0,0)); d = ImageDraw.Draw(im)
    cx = cy = s//2; R = s*0.40
    teeth = 44
    for i in range(teeth):
        a = 2*math.pi*i/teeth
        rr = R*1.06 if i % 2 == 0 else R*0.99
        x = cx+math.cos(a)*rr; y = cy+math.sin(a)*rr
        d.ellipse([x-9,y-9,x+9,y+9], fill=GREEN if i%2==0 else GOLD_SOFT)
    d.ellipse([cx-R,cy-R,cx+R,cy+R], outline=GREEN, width=8)
    d.ellipse([cx-R*0.84,cy-R*0.84,cx+R*0.84,cy+R*0.84], outline=GOLD, width=4)
    d.ellipse([cx-R*0.74,cy-R*0.74,cx+R*0.74,cy+R*0.74], fill=(240,247,243,255), outline=GREEN, width=3)
    lf = ImageFont.truetype(S+"Georgia Bold.ttf", int(R*0.9)); t="ЭГ"
    d.text((cx-d.textlength(t,font=lf)/2, cy-(sum(lf.getmetrics()))/2 - R*0.06), t, font=lf, fill=GREEN_DARK)
    sm = ImageFont.truetype(S+"Georgia.ttf", int(R*0.16)); st="2026"
    d.text((cx-d.textlength(st,font=sm)/2, cy+R*0.34), st, font=sm, fill=GOLD)
    for sgn in (-1,1):
        d.polygon([(cx+sgn*R*0.4,cy+R*0.9),(cx+sgn*R*0.75,cy+R*1.5),
                   (cx+sgn*R*0.45,cy+R*1.42),(cx+sgn*R*0.14,cy+R*1.02)],
                  fill=GREEN if sgn<0 else GREEN_DARK)
    return im

# ---- лавровый венок (для варианта 3) ----
def paste_leaf(base, cx, cy, ang, L, Wd, col):
    pad = 6
    lf = Image.new("RGBA", (L+2*pad, Wd+2*pad), (0,0,0,0))
    dd = ImageDraw.Draw(lf); dd.ellipse([pad, pad, pad+L, pad+Wd], fill=col)
    lf = lf.rotate(ang, expand=True, resample=Image.BICUBIC)
    base.alpha_composite(lf, (int(cx-lf.width/2), int(cy-lf.height/2)))

def wreath(base, cx, cy, R):
    N = 15
    for t in range(N):
        ang = 118 + t*(360-56)/(N-1)     # от 118° до 62° «длинным путём» (низ), сверху зазор
        a = math.radians(ang)
        px = cx + R*math.cos(a); py = cy + R*math.sin(a)
        mid = 1 - abs((t/(N-1)) - 0.5)*2  # 0..1..0
        L = int(70 + 46*mid); Wd = int(L*0.44)
        col = GREEN if t % 2 == 0 else GREEN_DARK
        paste_leaf(base, px, py, ang+96, L, Wd, col)
        # внутренний ряд листьев (гуще)
        px2 = cx + (R-42)*math.cos(a); py2 = cy + (R-42)*math.sin(a)
        paste_leaf(base, px2, py2, ang+70, int(L*0.8), int(Wd*0.8), GREEN_SOFT)

# ---- контент ----
BODY1 = ("за стабильно высокие результаты, упорство в работе и разумную "
         "инициативу, приносящую общему делу реальную пользу.")
BODY2 = ("Ваш вклад — это не разовый успех, а постоянство, на которое можно "
         "рассчитывать. Благодарим за профессионализм и желаем дальнейших достижений.")
D_POST = "Директор ООО «Экоград»"
D_NAME = "А. С. Щемелинин"
CITY   = "г. Брянск"
DATE   = "«___»  _________  2026 г."
RECIPIENTS = [("Сковороднев Евгений", ""), ("Гурова Кристина", "")]

def signatures(d, by):
    lx, rx, half = 168+250, W-168-250, 235
    center(d, lx, by-96, D_POST, GEO(44), GREY)
    d.line([(lx-half, by), (lx+half, by)], fill=INK, width=2)
    center(d, lx, by+18, D_NAME, GEO_I(52), INK)
    center(d, rx, by-96, CITY, GEO(44), GREY)
    d.line([(rx-half, by), (rx+half, by)], fill=INK, width=2)
    center(d, rx, by+18, DATE, GEO_I(44), INK)

# ==================================================================
# ВАРИАНТ 2 — «Зелёная шапка»
# ==================================================================
def theme_banner(name, pos):
    img = Image.new("RGBA", (W, H), CREAM); d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([60,60,W-60,H-60], radius=28, outline=GREEN, width=7)
    d.rounded_rectangle([82,82,W-82,H-82], radius=18, outline=GOLD, width=2)
    # зелёная шапка
    band_b = 720
    d.rounded_rectangle([82,82,W-82,band_b], radius=18, fill=GREEN)
    d.rectangle([82, 360, W-82, band_b], fill=GREEN)
    logo = crop_alpha(Image.open(LOGO_WHT).convert("RGBA"))
    lw = 820; lh = round(logo.height*lw/logo.width); logo = logo.resize((lw,lh), Image.LANCZOS)
    img.alpha_composite(logo, (CXP-lw//2, 150))
    center(d, CXP, 150+lh+34, "ПОЧЁТНАЯ  ГРАМОТА", GEO_B(118), WHITE, tr=10)
    center(d, CXP, band_b-92, "за добросовестный труд и профессионализм", GEO_I(40), (223,240,232))
    # тело
    y = 830
    center(d, CXP, y, "награждается", GEO_I(62), GOLD); y += 128
    center(d, CXP, y, name, GEO_B(122), GREEN_DARK, tr=2); y += 176
    if pos: center(d, CXP, y, pos, GEO_I(56), INK); y += 92
    y += 24
    maxw = W - 2*430
    y = para(d, CXP, y, BODY1, GEO(60), INK, maxw, 92); y += 44
    y = para(d, CXP, y, BODY2, GEO(56), INK, maxw, 86)
    md = seal(450); img.alpha_composite(md, (CXP-md.width//2, (H-1150)-md.height//2))
    d = ImageDraw.Draw(img, "RGBA")
    signatures(d, H-560)
    return img.convert("RGB")

# ==================================================================
# ВАРИАНТ 3 — «Лавровый венок» (премиальный минимализм)
# ==================================================================
def theme_laurel(name, pos):
    img = Image.new("RGBA", (W, H), CREAM); d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([112,112,W-112,H-112], radius=10, outline=GOLD, width=3)
    d.rounded_rectangle([130,130,W-130,H-130], radius=6, outline=GREEN, width=1)
    for (cxr, cyr) in [(130,130),(W-130,130),(130,H-130),(W-130,H-130)]:
        d.ellipse([cxr-9,cyr-9,cxr+9,cyr+9], fill=GREEN)
    logo = crop_alpha(Image.open(LOGO_SQ).convert("RGBA"))
    lw = 360; lh = round(logo.height*lw/logo.width); logo = logo.resize((lw,lh), Image.LANCZOS)
    img.alpha_composite(logo, (CXP-lw//2, 220))
    y = 220 + lh + 40
    center(d, CXP, y, "П О Ч Ё Т Н А Я   Г Р А М О Т А", GEO(96), GREEN_DARK, tr=2); y += 172
    # тонкий разделитель
    d.line([(CXP-330,y),(CXP-40,y)], fill=GOLD, width=2); d.line([(CXP+40,y),(CXP+330,y)], fill=GOLD, width=2)
    d.polygon([(CXP,y-12),(CXP+12,y),(CXP,y+12),(CXP-12,y)], fill=GREEN); y += 96
    center(d, CXP, y, "награждается", GEO_I(58), GREY); y += 122
    center(d, CXP, y, name, GEO_B(126), GREEN_DARK, tr=2); y += 190
    maxw = W - 2*440
    y = para(d, CXP, y, BODY1, GEO(58), INK, maxw, 90); y += 44
    y = para(d, CXP, y, BODY2, GEO(54), INK, maxw, 84)
    # лавровый венок + звезда
    wc_y = H - 1120
    wreath(img, CXP, wc_y, 210)
    d = ImageDraw.Draw(img, "RGBA")
    star(d, CXP, wc_y, 66, GREEN)
    star(d, CXP, wc_y, 30, GOLD_SOFT)
    center(d, CXP, wc_y+120, "2026", GEO_I(44), GOLD)
    signatures(d, H-520)
    return img.convert("RGB")

# ==================================================================
# ВАРИАНТ 4 — «Современный акцент» (геометрия, sans+serif)
# ==================================================================
def theme_modern(name, pos):
    img = Image.new("RGBA", (W, H), (250,250,248)); d = ImageDraw.Draw(img, "RGBA")
    # угловые треугольники
    tl = 660
    d.polygon([(0,0),(tl,0),(0,tl)], fill=GREEN)
    d.polygon([(0,0),(int(tl*0.62),0),(0,int(tl*0.62))], fill=GREEN_DARK)
    d.line([(tl+20,0),(0,tl+20)], fill=GOLD, width=6)
    d.polygon([(W,H),(W-tl,H),(W,H-tl)], fill=GREEN)
    d.polygon([(W,H),(W-int(tl*0.62),H),(W,H-int(tl*0.62))], fill=GREEN_DARK)
    d.line([(W-tl-20,H),(W,H-tl-20)], fill=GOLD, width=6)
    # тонкая рамка
    d.rectangle([54,54,W-54,H-54], outline=GREEN, width=4)
    # логотип
    logo = crop_alpha(Image.open(LOGO_SQ).convert("RGBA"))
    lw = 340; lh = round(logo.height*lw/logo.width); logo = logo.resize((lw,lh), Image.LANCZOS)
    img.alpha_composite(logo, (CXP-lw//2, 300))
    y = 300 + lh + 46
    center(d, CXP, y, "ПОЧЁТНАЯ ГРАМОТА", AR_BL(104), GREEN_DARK, tr=4); y += 168
    d.rectangle([CXP-150, y, CXP+150, y+8], fill=GOLD); y += 70
    center(d, CXP, y, "Н А Г Р А Ж Д А Е Т С Я", AR(48), GREY, tr=2); y += 128
    center(d, CXP, y, name, GEO_B(126), GREEN_DARK, tr=1); y += 168
    d.rectangle([CXP-220, y, CXP+220, y+6], fill=GREEN); y += 60
    maxw = W - 2*440
    y = para(d, CXP, y, BODY1, GEO(58), INK, maxw, 90); y += 44
    y = para(d, CXP, y, BODY2, GEO(54), INK, maxw, 84)
    # плоский бейдж
    bc_y = H - 1150; R = 158
    d.ellipse([CXP-R,bc_y-R,CXP+R,bc_y+R], fill=GREEN)
    d.ellipse([CXP-R-16,bc_y-R-16,CXP+R+16,bc_y+R+16], outline=GOLD, width=5)
    bf = GEO_B(150); t="ЭГ"
    d.text((CXP-d.textlength(t,font=bf)/2, bc_y-(sum(bf.getmetrics()))/2 - 6), t, font=bf, fill=WHITE)
    star(d, CXP, bc_y+R+70, 34, GOLD)
    # подписи (sans-подписи), приподняты и уведены от угловых треугольников
    by = H - 600
    lx, rx, half = 168+260, W-168-300, 230
    center(d, lx, by-96, D_POST, AR(42), GREY)
    d.line([(lx-half,by),(lx+half,by)], fill=INK, width=2)
    center(d, lx, by+18, D_NAME, GEO_I(52), INK)
    center(d, rx, by-96, CITY, AR(42), GREY)
    d.line([(rx-half,by),(rx+half,by)], fill=INK, width=2)
    center(d, rx, by+18, DATE, GEO_I(42), INK)
    return img.convert("RGB")

# ---- вывод ----
def save_docx(png, docx):
    from docx import Document
    from docx.shared import Mm, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    doc = Document(); sec = doc.sections[0]
    sec.page_width = Mm(PAGE_W_MM); sec.page_height = Mm(PAGE_H_MM)
    sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Mm(0)
    sec.header_distance = sec.footer_distance = Mm(0)
    p = doc.paragraphs[0] if doc.paragraphs else doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE   # НЕ exact — иначе Word обрезает картинку в белый лист
    r = p.add_run(); r.font.size = Pt(1)
    r.add_picture(png, width=Mm(PAGE_W_MM-2))
    doc.save(docx)

VARIANTS = [("вариант2_зелёная-шапка", theme_banner),
            ("вариант3_лавровый-венок", theme_laurel),
            ("вариант4_современный", theme_modern)]

def slug(s): return s.replace(" ", "_")

for vname, fn in VARIANTS:
    for name, pos in RECIPIENTS:
        img = fn(name, pos)
        base = os.path.join(OUT, f"Грамота_{slug(name)}__{vname}")
        img.save(base + ".png", "PNG", dpi=(DPI, DPI))
        img.save(base + ".pdf", "PDF", resolution=DPI)
        try: save_docx(base + ".png", base + ".docx")
        except Exception as e:
            import traceback; traceback.print_exc(); print("docx skip:", e)
        print("saved:", base)
print("Готово. Папка:", OUT)
