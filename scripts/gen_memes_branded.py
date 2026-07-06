# -*- coding: utf-8 -*-
"""Брендированные мем-карточки Экоград 1080x1080 (setup / punchline)."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = "/Users/mac/Desktop/eco/memes"
os.makedirs(OUT, exist_ok=True)
S = 1080
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
def font(sz): return ImageFont.truetype(FB, sz)

# палитры (верх, низ, акцент-цвет панчлайна)
THEMES = {
    "green":  ((33,140,82),  (10,55,32),  (214,255,90)),
    "teal":   ((22,130,128), (8,50,55),   (255,220,90)),
    "blue":   ((38,120,200), (15,45,95),  (255,225,90)),
    "violet": ((96,72,180),  (40,28,90),  (214,255,90)),
}

def gradient(c1, c2):
    top, bot = np.array(c1, float), np.array(c2, float)
    t = np.linspace(0, 1, S)[:, None]
    col = top[None,:]*(1-t) + bot[None,:]*t
    return np.repeat(col[:,None,:], S, axis=1).astype(np.uint8)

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

def block(d, text, fnt, top, color, maxw=S-150, lh=1.1, stroke=5):
    lines = wrap(d, text, fnt, maxw)
    asc,desc = fnt.getmetrics(); step=int((asc+desc)*lh)
    y=top
    for ln in lines:
        w=d.textlength(ln, font=fnt)
        d.text(((S-w)//2, y), ln, font=fnt, fill=color,
               stroke_width=stroke, stroke_fill=(0,0,0))
        y+=step
    return y

def card(name, setup, punch, theme="green", ssize=58, psize=78):
    c1,c2,acc = THEMES[theme]
    img = Image.fromarray(gradient(c1,c2)).convert("RGB")
    d = ImageDraw.Draw(img)
    # верхняя плашка бренда
    d.rectangle([0,0,S,96], fill=(0,0,0))
    f=font(44); txt="ЭКОГРАД  •  вторсырьё"
    w=d.textlength(txt, font=f); d.text(((S-w)//2,24), txt, font=f, fill=acc)
    # setup (белый) — верхняя половина
    y = block(d, setup, font(ssize), 220, (255,255,255), lh=1.12, stroke=4)
    # разделитель
    d.line([180, y+30, S-180, y+30], fill=acc, width=6)
    # punchline (акцент) — крупнее
    block(d, punch, font(psize), y+70, acc, lh=1.08, stroke=6)
    # футер CTA
    d.rectangle([0,S-92,S,S], fill=(0,0,0))
    f2=font(38); t2="сдай макулатуру и полиэтилен  →  @ecograd"
    w2=d.textlength(t2, font=f2); d.text(((S-w2)//2,S-66), t2, font=f2, fill=(255,255,255))
    img.save(f"{OUT}/{name}.png"); print("save", name)

# ===== самые смешные, под Экоград =====
card("01_potencial", "мусор: я бесполезен",
     "вторсырьё: я бесполезен С ПОТЕНЦИАЛОМ", "green", 64, 70)

card("02_telefon", "вторсырьё можно перерабатывать бесконечно",
     "мой телефон умер, потому что я открыл камеру", "violet", 54, 62)

card("03_psiholog", "стресс? пойду сдам макулатуру",
     "дешевле психолога и реально помогает", "teal", 60, 66)

card("04_byvshie", "вторсырьё — это как бывшие",
     "дай вторую жизнь, но не возвращай на свалку прошлого", "blue", 60, 58)

card("05_fbr", "пластиковая бутылка: просто существую",
     "я с энергией ФБР: ты идёшь на переработку, дружок", "green", 56, 60)

card("06_kit", "экология 2026 это не «спаси кита»",
     "а «помой банку и дойди до бака»", "teal", 58, 70)

card("07_zanachka", "мама нашла мою заначку",
     "а там 30 кг макулатуры на сдачу", "violet", 62, 72)

card("08_kollekcia", "2014: коллекционирую кроссовки",
     "2026: коллекционирую чистый картон на сдачу", "blue", 60, 62)

print("\nГотово:", OUT)
