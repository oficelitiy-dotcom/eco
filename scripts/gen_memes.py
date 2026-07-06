# -*- coding: utf-8 -*-
"""Генератор мем-картинок 1080x1080 для Экоград: макулатура / полиэтилен."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = "/Users/mac/Desktop/eco/memes"
os.makedirs(OUT, exist_ok=True)
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FR = "/System/Library/Fonts/Supplemental/Arial.ttf"
S = 1080

def font(bold, size):
    return ImageFont.truetype(FB if bold else FR, size)

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def draw_block(draw, text, fnt, cx, top, maxw, fill, stroke=None, sw=0, lh=1.12, align_center=True):
    lines = wrap(draw, text, fnt, maxw)
    asc, desc = fnt.getmetrics()
    step = int((asc + desc) * lh)
    y = top
    for ln in lines:
        w = draw.textlength(ln, font=fnt)
        x = cx - w/2 if align_center else cx
        if stroke:
            draw.text((x, y), ln, font=fnt, fill=fill, stroke_width=sw, stroke_fill=stroke)
        else:
            draw.text((x, y), ln, font=fnt, fill=fill)
        y += step
    return y

def circle_x(d, cx, cy, r, col):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=col, width=14)
    o = int(r*0.45)
    d.line([cx-o, cy-o, cx+o, cy+o], fill=col, width=16)
    d.line([cx-o, cy+o, cx+o, cy-o], fill=col, width=16)

def circle_check(d, cx, cy, r, col):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=col, width=14)
    d.line([cx-int(r*0.45), cy+int(r*0.05), cx-int(r*0.1), cy+int(r*0.4)], fill=col, width=18)
    d.line([cx-int(r*0.1), cy+int(r*0.4), cx+int(r*0.5), cy-int(r*0.4)], fill=col, width=18)

def brand(d):
    f = font(True, 34)
    txt = "ЭКОГРАД  ·  сдай вторсырьё"
    w = d.textlength(txt, font=f)
    d.text(((S-w)/2, S-58), txt, font=f, fill=(255,255,255))

# ---------- ШАБЛОН «ВЫБОР» (два цветных блока) ----------
def choice(name, bad, good):
    img = Image.new("RGB", (S, S))
    d = ImageDraw.Draw(img)
    d.rectangle([0,0,S,S//2], fill=(231,76,60))      # красный
    d.rectangle([0,S//2,S,S], fill=(39,174,96))      # зелёный
    circle_x(d, 150, S//4, 70, (255,255,255))
    circle_check(d, 150, S//2 + S//4, 70, (255,255,255))
    f = font(True, 60)
    draw_block(d, bad,  f, (260+S)//2, 150, S-330, (255,255,255), lh=1.08, align_center=True)
    draw_block(d, good, f, (260+S)//2, S//2+150, S-330, (255,255,255), lh=1.08, align_center=True)
    img.save(f"{OUT}/{name}.png")
    print("save", name)

# ---------- ШАБЛОН «КАРТОЧКА» (фон + крупный текст + подпись) ----------
def card(name, big, small, c1, c2):
    img = Image.new("RGB", (S, S), c1)
    d = ImageDraw.Draw(img)
    for y in range(S):                                # вертикальный градиент
        t = y/S
        col = tuple(int(c1[i]*(1-t)+c2[i]*t) for i in range(3))
        d.line([(0,y),(S,y)], fill=col)
    yb = draw_block(d, big, font(True, 92), S/2, 150, S-160, (255,255,255),
                    stroke=(0,0,0), sw=6, lh=1.05)
    draw_block(d, small, font(True, 46), S/2, yb+50, S-180, (255,255,255),
               stroke=(0,0,0), sw=3, lh=1.12)
    brand(d)
    img.save(f"{OUT}/{name}.png")
    print("save", name)

# ===================== МАКУЛАТУРА =====================
choice("makulatura_vybor",
        "Выкинул картон\nв общий бак",
        "Сдал макулатуру\nв Экоград")

card("makulatura_derevya",
     "1 ТОННА МАКУЛАТУРЫ = 17 ДЕРЕВЬЕВ",
     "а ты просто выкинул коробку, бро? 🌳",
     (46,134,76), (16,80,45))

card("makulatura_aktiv",
     "ЭТО НЕ ХЛАМ. ЭТО АКТИВ.",
     "100 кг макулатуры — и ты уже инвестор 📈",
     (52,152,109), (20,70,50))

# ===================== ПОЛИЭТИЛЕН =====================
choice("polietilen_vybor",
        "Плёнку\nна свалку",
        "Полиэтилен\nна переработку")

card("polietilen_400",
     "ПОЛИЭТИЛЕН ЖИВЁТ 400 ЛЕТ",
     "или сдаётся в Экоград и живёт заново ♻️",
     (41,128,185), (20,60,110))

card("polietilen_bessmertie",
     "ПАКЕТ: Я МНОГОРАЗОВЫЙ. ПЛЁНКА НА ПЕРЕРАБОТКЕ: Я БЕССМЕРТНЫЙ.",
     "реинкарнация по-эко 🔁",
     (52,152,219), (25,70,120))

print("\nГотово, папка:", OUT)
