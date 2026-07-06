# -*- coding: utf-8 -*-
"""Мемы Экоград на популярных форматах: Galaxy Brain + Drake. PNG."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = "/Users/mac/Desktop/eco/memes_formats"
os.makedirs(OUT, exist_ok=True)
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
def font(sz): return ImageFont.truetype(FB, sz)

def wrap(d, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t=(cur+" "+w).strip()
        if d.textlength(t, font=fnt)<=maxw: cur=t
        else:
            if cur: lines.append(cur)
            cur=w
    if cur: lines.append(cur)
    return lines

def text_box(d, text, fnt, x, y, w, h, fill=(20,20,20)):
    """Текст по центру прямоугольника (x,y,w,h)."""
    lines = wrap(d, text, fnt, w-30)
    asc,desc = fnt.getmetrics(); step=int((asc+desc)*1.06)
    ty = y + (h - step*len(lines))//2
    for ln in lines:
        lw = d.textlength(ln, font=fnt)
        d.text((x + (w-lw)//2, ty), ln, font=fnt, fill=fill)
        ty += step

# ---------- мозг с сиянием ----------
def brain(size, glow):
    """RGBA картинка мозга size×size. glow: 0..3 — сила/космос свечения."""
    img = Image.new("RGBA", (size, size), (0,0,0,0))
    # свечение (радиальный градиент)
    glow_cols = [(120,120,140), (255,245,180), (255,210,90), (180,130,255)]
    gc = glow_cols[glow]
    yy, xx = np.mgrid[0:size, 0:size]
    cx=cy=size/2
    r = np.sqrt((xx-cx)**2 + (yy-cy)**2)/(size/2)
    inten = np.clip(1 - r, 0, 1) ** (2.2 - glow*0.5)
    halo = np.zeros((size,size,4), np.uint8)
    for i in range(3): halo[...,i] = (gc[i]*inten).astype(np.uint8)
    halo[...,3] = (inten*255*(0.45+0.18*glow)).astype(np.uint8)
    img = Image.alpha_composite(img, Image.fromarray(halo))
    d = ImageDraw.Draw(img)
    # сам мозг — розовая «гулька» из эллипсов
    pink=(232,150,176); dpk=(190,95,130)
    cx=size//2; cy=size//2; R=int(size*0.28)
    d.ellipse([cx-R-30, cy-R, cx-30+R-30, cy+R], fill=pink, outline=dpk, width=5)
    d.ellipse([cx-R+30, cy-R, cx+30+R+30, cy+R], fill=pink, outline=dpk, width=5)
    d.ellipse([cx-R, cy-R-6, cx+R, cy+R-6], fill=pink, outline=dpk, width=5)
    # извилины
    for off in (-26, 0, 26):
        d.arc([cx-40+off, cy-40, cx+40+off, cy+40], 200, 340, fill=dpk, width=5)
    # ствол
    d.rounded_rectangle([cx-12, cy+R-12, cx+12, cy+R+22], radius=8, fill=pink, outline=dpk, width=4)
    return img

def galaxy_brain(name, tag, tiers, accent):
    W=1080; rowh=330; H=110+rowh*4+70
    img=Image.new("RGB",(W,H),(15,15,18)); d=ImageDraw.Draw(img)
    # шапка
    d.rectangle([0,0,W,96], fill=(0,0,0))
    f=font(44); t=f"ЭКОГРАД  •  {tag}"; tw=d.textlength(t,font=f)
    d.text(((W-tw)//2,22), t, font=f, fill=accent)
    brain_x = W-360
    for i,(txt,glow) in enumerate(tiers):
        y0 = 110 + i*rowh
        # фон строки чередуем
        d.rectangle([0,y0, W, y0+rowh-6], fill=(28,28,34) if i%2 else (20,20,26))
        d.rectangle([brain_x-20,y0, W, y0+rowh-6], fill=(0,0,0))
        # текст слева
        text_box(d, txt, font(52), 40, y0, brain_x-80, rowh-6, fill=(255,255,255))
        # мозг справа
        b = brain(rowh-30, glow)
        img.paste(b, (brain_x, y0+8), b)
    # футер
    d.rectangle([0,H-66,W,H], fill=(0,0,0))
    f2=font(36); t2="чем выше уровень — тем ближе к Экоград ♻"
    t2="чем выше уровень - тем ближе к Экограду"
    tw2=d.textlength(t2,font=f2); d.text(((W-tw2)//2,H-50), t2, font=f2, fill=(255,255,255))
    img.save(f"{OUT}/{name}.png"); print("save", name)

# ---------- DRAKE ----------
def drake_figure(d, cx, cy, mode, jacket):
    """Простой стилизованный персонаж. mode: 'no'/'yes'."""
    skin=(214,170,128); dsk=(150,110,80)
    # куртка
    d.rounded_rectangle([cx-95, cy+30, cx+95, cy+200], radius=40, fill=jacket, outline=(0,0,0), width=4)
    # шея
    d.rectangle([cx-22, cy-2, cx+22, cy+45], fill=skin, outline=(0,0,0), width=3)
    # голова
    d.ellipse([cx-60, cy-110, cx+60, cy+25], fill=skin, outline=(0,0,0), width=4)
    # волосы/борода штрихом
    d.arc([cx-60, cy-115, cx+60, cy+10], 200, 340, fill=(40,30,25), width=10)
    if mode=="no":
        # отвернулся: глаза прищур, ладонь поднята
        d.line([cx-30, cy-40, cx-12, cy-44], fill=(20,20,20), width=5)
        d.line([cx+12, cy-44, cx+30, cy-40], fill=(20,20,20), width=5)
        d.arc([cx-22, cy-25, cx+22, cy+5], 200, 340, fill=(20,20,20), width=5)  # рот недовольный
        # рука с ладонью (стоп)
        d.rounded_rectangle([cx+60, cy-70, cx+120, cy-30], radius=20, fill=skin, outline=(0,0,0), width=3)
        d.ellipse([cx+110, cy-95, cx+170, cy-20], fill=skin, outline=(0,0,0), width=4)
    else:
        # одобряет: улыбка, палец указывает
        d.ellipse([cx-32, cy-48, cx-18, cy-34], fill=(20,20,20))
        d.ellipse([cx+18, cy-48, cx+32, cy-34], fill=(20,20,20))
        d.arc([cx-26, cy-30, cx+26, cy+12], 20, 160, fill=(20,20,20), width=6)   # улыбка
        # указующая рука вправо
        d.rounded_rectangle([cx+60, cy-10, cx+150, cy+28], radius=18, fill=skin, outline=(0,0,0), width=3)
        d.ellipse([cx+140, cy-12, cx+180, cy+28], fill=skin, outline=(0,0,0), width=4)

def drake(name, tag, reject, approve, accent, jacket=(210,180,90)):
    W=1080; H=1080; img=Image.new("RGB",(W,H),(245,245,245)); d=ImageDraw.Draw(img)
    half=H//2
    # панели
    d.rectangle([0,0,W,half], fill=(247,221,221))      # верх — «нет» (тёплый красный)
    d.rectangle([0,half,W,H], fill=(221,243,228))      # низ — «да» (зелёный)
    d.line([0,half,W,half], fill=(255,255,255), width=6)
    # фигуры слева
    drake_figure(d, 250, 150, "no", jacket)
    drake_figure(d, 250, half+150, "yes", jacket)
    # тексты справа
    text_box(d, reject, font(62), 470, 0, W-500, half, fill=(30,30,30))
    text_box(d, approve, font(62), 470, half, W-500, half, fill=(20,70,40))
    # шапка-бренд (поверх, маленькая)
    d.rectangle([0,0,W,70], fill=(0,0,0))
    f=font(38); t=f"ЭКОГРАД  •  {tag}"; tw=d.textlength(t,font=f)
    d.text(((W-tw)//2,16), t, font=f, fill=accent)
    img.save(f"{OUT}/{name}.png"); print("save", name)

LIME=(214,255,90); CYAN=(150,255,235); AMBER=(255,225,140)

# ============ GALAXY BRAIN ============
galaxy_brain("brain_makulatura", "МАКУЛАТУРА", [
    ("выкинуть макулатуру в общий мусор", 0),
    ("донести до бака и оставить рядом", 1),
    ("копить и сдавать в Экоград", 2),
    ("макулатура = актив, ты инвестор планеты", 3),
], LIME)

galaxy_brain("brain_karton", "КАРТОН", [
    ("смять коробку и выбросить", 0),
    ("сложить коробки в углу на «потом»", 1),
    ("сдать картон в Экоград", 2),
    ("дать картону 7-ю жизнь и спасти деревья", 3),
], AMBER)

galaxy_brain("brain_polietilen", "ПОЛИЭТИЛЕН", [
    ("выкинуть пакет в мусор", 0),
    ("использовать как мусорный мешок", 1),
    ("сдать плёнку и пакеты в Экоград", 2),
    ("бессмертная плёнка, вечный ресайкл", 3),
], CYAN)

# ============ DRAKE ============
drake("drake_makulatura", "МАКУЛАТУРА",
      "выкинуть макулатуру в общий бак",
      "сдать в Экоград и получить W", LIME)

drake("drake_karton", "КАРТОН",
      "смять коробку в мусорку",
      "сдать картон на переработку", AMBER)

drake("drake_polietilen", "ПОЛИЭТИЛЕН",
      "плёнку и пакеты на свалку",
      "полиэтилен в Экоград, живёт заново", CYAN)

print("\nГотово:", OUT)
