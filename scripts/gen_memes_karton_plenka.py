# -*- coding: utf-8 -*-
"""Брендированные мемы Экоград: КАРТОН и ПОЛИЭТИЛЕН. PNG 1080x1080."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = "/Users/mac/Desktop/eco/memes"
os.makedirs(OUT, exist_ok=True)
S = 1080
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
def font(sz): return ImageFont.truetype(FB, sz)

THEMES = {
    "karton": ((176,120,52), (74,44,14),  (255,232,150)),   # крафт/янтарь
    "plenka": ((34,120,190), (12,44,92),  (180,255,235)),   # синий/бирюза
    "makul":  ((40,150,86),  (12,62,36),  (214,255,120)),   # зелёный/лайм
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
        d.text(((S-w)//2, y), ln, font=fnt, fill=color, stroke_width=stroke, stroke_fill=(0,0,0))
        y+=step
    return y

def chip(d, text, cx, top, acc):
    f=font(34); tw=d.textlength(text, font=f); pad=22
    x0=cx-tw//2-pad; x1=cx+tw//2+pad
    d.rounded_rectangle([x0, top, x1, top+56], radius=28, fill=acc)
    d.text((cx-tw//2, top+8), text, font=f, fill=(20,20,20))

def card(name, tag, setup, punch, theme, ssize=58, psize=74):
    c1,c2,acc = THEMES[theme]
    img = Image.fromarray(gradient(c1,c2)).convert("RGB")
    d = ImageDraw.Draw(img)
    # бренд-плашка
    d.rectangle([0,0,S,92], fill=(0,0,0))
    f=font(44); t="ЭКОГРАД  •  вторсырьё"; w=d.textlength(t, font=f)
    d.text(((S-w)//2,22), t, font=f, fill=acc)
    # чип категории
    chip(d, tag, S//2, 130, acc)
    # setup
    y = block(d, setup, font(ssize), 240, (255,255,255), lh=1.12, stroke=4)
    d.line([180, y+28, S-180, y+28], fill=acc, width=6)
    # punchline
    block(d, punch, font(psize), y+66, acc, lh=1.08, stroke=6)
    # футер
    d.rectangle([0,S-90,S,S], fill=(0,0,0))
    f2=font(36); t2="сдай картон и плёнку  →  Экоград @ecograd"
    w2=d.textlength(t2, font=f2); d.text(((S-w2)//2,S-64), t2, font=f2, fill=(255,255,255))
    img.save(f"{OUT}/{name}.png"); print("save", name)

# ================= КАРТОН =================
card("karton_1", "КАРТОН", "картон: меня переработают 7 раз",
     "я: я даже понедельник не пережил", "karton", 60, 70)
card("karton_2", "КАРТОН", "коробка после доставки думала это конец",
     "а это был Экоград и новая жизнь", "karton", 56, 68)
card("karton_3", "КАРТОН", "мама нашла мою заначку",
     "а там 30 кг картона на сдачу", "karton", 62, 74)
card("karton_4", "КАРТОН", "2014: коллекционирую кроссовки",
     "2026: коллекционирую чистый картон", "karton", 60, 66)
card("karton_5", "КАРТОН", "это не хлам в углу",
     "это АКТИВ. неси в Экоград", "karton", 62, 78)

# ================ ПОЛИЭТИЛЕН ================
card("plenka_1", "ПОЛИЭТИЛЕН", "полиэтилен живёт 400 лет",
     "или сдаётся в Экоград и живёт заново", "plenka", 64, 64)
card("plenka_2", "ПОЛИЭТИЛЕН", "пакет: я многоразовый",
     "плёнка после переработки: я БЕССМЕРТНЫЙ", "plenka", 62, 66)
card("plenka_3", "ПОЛИЭТИЛЕН", "плёнка: просто существую",
     "я с энергией ФБР: ты идёшь на переработку", "plenka", 60, 60)
card("plenka_4", "ПОЛИЭТИЛЕН", "не выбрасывай плёнку",
     "она ещё станет новой плёнкой. реинкарнация по-эко", "plenka", 64, 58)
card("plenka_5", "ПОЛИЭТИЛЕН", "стретч и пакеты на свалку — это L",
     "стретч и пакеты в Экоград — это W", "plenka", 56, 70)

# ================ МАКУЛАТУРА ================
card("makul_1", "МАКУЛАТУРА", "1 тонна макулатуры = 17 деревьев",
     "а ты просто выкинул коробку, бро?", "makul", 60, 70)
card("makul_2", "МАКУЛАТУРА", "стресс? пойду сдам макулатуру",
     "дешевле психолога и реально помогает", "makul", 62, 64)
card("makul_3", "МАКУЛАТУРА", "100 кг макулатуры это не мусор",
     "это АКТИВ. ты буквально инвестор", "makul", 60, 70)
card("makul_4", "МАКУЛАТУРА", "выкинул в общий бак — L",
     "сдал в Экоград — W", "makul", 64, 82)
card("makul_5", "МАКУЛАТУРА", "старая газета думала её забыли",
     "а Экоград сделал из неё новую коробку", "makul", 56, 64)

print("\nГотово:", OUT)
