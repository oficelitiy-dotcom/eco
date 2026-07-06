# -*- coding: utf-8 -*-
"""Генерация MP4-реелсов 1080x1920 (анимированные текст-карточки) для Экоград."""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio.v2 as imageio

OUT = "/Users/mac/Desktop/eco/reels_video"
os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 25
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

def font(sz): return ImageFont.truetype(FB, sz)

def gradient(c1, c2):
    top = np.array(c1, float); bot = np.array(c2, float)
    t = np.linspace(0, 1, H)[:, None]
    col = (top[None, :] * (1 - t) + bot[None, :] * t)
    return np.repeat(col[:, None, :], W, axis=1).astype(np.uint8)

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def icon_check(d, cx, cy, r):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(255,255,255), width=16)
    d.line([cx-int(r*.45), cy+int(r*.05), cx-int(r*.08), cy+int(r*.42)], fill=(255,255,255), width=22)
    d.line([cx-int(r*.08), cy+int(r*.42), cx+int(r*.5), cy-int(r*.42)], fill=(255,255,255), width=22)

def icon_x(d, cx, cy, r):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(255,255,255), width=16)
    o = int(r*.45)
    d.line([cx-o, cy-o, cx+o, cy+o], fill=(255,255,255), width=22)
    d.line([cx-o, cy+o, cx+o, cy-o], fill=(255,255,255), width=22)

def make_scene_layer(text, size, icon=None, sub=None):
    """RGBA-слой с текстом по центру (+ иконка сверху, + подпись снизу)."""
    layer = Image.new("RGBA", (W, H), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    fnt = font(size)
    lines = wrap(d, text, fnt, W-160)
    asc, desc = fnt.getmetrics(); step = int((asc+desc)*1.1)
    block_h = step*len(lines)
    icon_h = 240 if icon else 0
    sub_h = 90 if sub else 0
    total = icon_h + block_h + sub_h
    y = (H - total)//2
    if icon:
        cy = y + 110
        (icon_check if icon=="check" else icon_x)(d, W//2, cy, 90)
        y += icon_h
    for ln in lines:
        w = d.textlength(ln, font=fnt)
        d.text(((W-w)//2, y), ln, font=fnt, fill=(255,255,255,255),
               stroke_width=6, stroke_fill=(0,0,0,255))
        y += step
    if sub:
        fs = font(46); w = d.textlength(sub, font=fs)
        d.text(((W-w)//2, y+20), sub, font=fs, fill=(255,255,255,255),
               stroke_width=3, stroke_fill=(0,0,0,255))
    return layer

def brand_layer():
    layer = Image.new("RGBA", (W, H), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    f = font(40); txt = "ЭКОГРАД"
    w = d.textlength(txt, font=f)
    d.text(((W-w)//2, 90), txt, font=f, fill=(255,255,255,255), stroke_width=3, stroke_fill=(0,0,0,160))
    f2 = font(28); t2 = "вторсырьё · переработка"
    w2 = d.textlength(t2, font=f2)
    d.text(((W-w2)//2, 145), t2, font=f2, fill=(255,255,255,230))
    # низ — призыв
    f3 = font(34); t3 = "сдай вторсырьё · Экоград"
    w3 = d.textlength(t3, font=f3)
    d.text(((W-w3)//2, H-120), t3, font=f3, fill=(255,255,255,255), stroke_width=3, stroke_fill=(0,0,0,160))
    return layer

def render(name, bg, scenes):
    """scenes: list of dict(text,size,dur,icon,sub). bg: np-array gradient."""
    bg_img = Image.fromarray(bg).convert("RGBA")
    brand = brand_layer()
    base = Image.alpha_composite(bg_img, brand)
    path = f"{OUT}/{name}.mp4"
    wr = imageio.get_writer(path, fps=FPS, codec="libx264", quality=8,
                            macro_block_size=8, ffmpeg_params=["-pix_fmt","yuv420p"])
    for sc in scenes:
        layer = make_scene_layer(sc["text"], sc["size"], sc.get("icon"), sc.get("sub"))
        nframes = int(sc["dur"]*FPS)
        for i in range(nframes):
            p = i/max(nframes-1,1)
            # fade-in 0..0.25, hold, без fade-out (склейка циклом)
            fin = min(p/0.22, 1.0)
            pop = 0.94 + 0.06*min(p/0.22, 1.0)          # лёгкий зум
            drift = int((1-fin)*40)                      # текст всплывает снизу
            frame = base.copy()
            lw, lh = layer.size
            scaled = layer.resize((int(lw*pop), int(lh*pop)))
            sw, sh = scaled.size
            # альфа слоя * fin
            a = scaled.split()[3].point(lambda v: int(v*fin))
            scaled.putalpha(a)
            ox = (W - sw)//2; oy = (H - sh)//2 + drift
            frame.alpha_composite(scaled, (ox, oy))
            wr.append_data(np.array(frame.convert("RGB")))
    wr.close()
    print("save", path)

GREEN = gradient((46,160,90), (12,70,40))
BLUE  = gradient((44,140,210), (18,55,110))

# ---- REELS #1 МАКУЛАТУРА W/L ----
render("01_makulatura_WL", GREEN, [
    {"text":"POV: у тебя коробка после доставки","size":78,"dur":2.2},
    {"text":"выкинул в общий бак","size":92,"dur":2.0,"icon":"x","sub":"это L"},
    {"text":"сдал в Экоград","size":92,"dur":2.0,"icon":"check","sub":"это W"},
    {"text":"1 тонна макулатуры = 17 деревьев","size":80,"dur":2.2},
    {"text":"не будь L-чел. сдавай.","size":96,"dur":2.0},
])

# ---- REELS #2 ПОЛИЭТИЛЕН Glow up ----
render("02_polietilen_glowup", BLUE, [
    {"text":"полиэтилен живёт 400 лет","size":92,"dur":2.4},
    {"text":"или сдаётся в Экоград","size":88,"dur":2.0},
    {"text":"и живёт заново","size":104,"dur":2.0,"sub":"переработка = бессмертие"},
    {"text":"плёнка выбрала glow up","size":92,"dur":2.2},
    {"text":"а ты?","size":140,"dur":1.8},
])

# ---- REELS #3 «3 факта» ----
render("03_3_fakta", GREEN, [
    {"text":"3 факта, после которых ты пойдёшь сдавать вторсырьё","size":74,"dur":2.4},
    {"text":"1 тонна макулатуры спасает 17 деревьев","size":80,"dur":2.2},
    {"text":"полиэтилен перерабатывается бесконечно","size":78,"dur":2.2},
    {"text":"а выкинутый пакет лежит на свалке 400 лет","size":76,"dur":2.2},
    {"text":"выбор за тобой. Экоград рядом.","size":86,"dur":2.0},
])

print("\nГотово, папка:", OUT)
