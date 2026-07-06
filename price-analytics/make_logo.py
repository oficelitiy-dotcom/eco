#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генерирует логотип ЭКОГРАД (лист в круге + вордмарк) в 2 вариантах: light/dark."""
import os
from PIL import Image, ImageDraw, ImageFont
from matplotlib import font_manager

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "logo")
os.makedirs(OUT, exist_ok=True)

def find_font(bold=True):
    for name in (["DejaVu Sans Bold", "Arial Bold"] if bold else ["DejaVu Sans", "Arial"]):
        try:
            return font_manager.findfont(font_manager.FontProperties(
                family=name.replace(" Bold", ""), weight="bold" if bold else "normal"))
        except Exception:
            pass
    return font_manager.findfont(font_manager.FontProperties())

F_BOLD = find_font(True)
F_REG = find_font(False)

W, H = 1100, 240
SS = 3  # суперсэмплинг

def leaf(draw, cx, cy, r, color):
    """Простой лист: повёрнутый эллипс + прожилка."""
    layer = Image.new("RGBA", (r * 4, r * 4), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([r * 2 - int(r * 0.62), r * 2 - r, r * 2 + int(r * 0.62), r * 2 + r],
               fill=color)
    layer = layer.rotate(-40, resample=Image.BICUBIC, center=(r * 2, r * 2))
    return layer

def build(variant):
    if variant == "light":
        circle = (46, 125, 50, 255)     # зелёный
        leafc = (255, 255, 255, 255)
        name_c = (27, 58, 42, 255)      # тёмно-зелёный
        tag_c = (46, 125, 50, 255)
    else:  # dark
        circle = (139, 195, 74, 255)    # лайм
        leafc = (27, 94, 32, 255)
        name_c = (255, 255, 255, 255)
        tag_c = (200, 230, 201, 255)

    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # иконка-круг
    cx, cy, R = 120 * SS, 120 * SS, 100 * SS
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=circle)
    # три листа по кругу (эко-розетка)
    lr = int(R * 0.62)
    for ang in (0, 120, 240):
        lf = leaf(d, 0, 0, lr, leafc)
        lf = lf.rotate(ang, resample=Image.BICUBIC, center=(lr * 2, lr * 2))
        # смещаем лист от центра наружу
        import math
        off = int(R * 0.34)
        ox = int(cx - lr * 2 + off * math.sin(math.radians(ang)))
        oy = int(cy - lr * 2 - off * math.cos(math.radians(ang)))
        img.alpha_composite(lf, (ox, oy))

    # вордмарк
    name_font = ImageFont.truetype(F_BOLD, 118 * SS)
    tag_font = ImageFont.truetype(F_REG, 40 * SS)
    tx = 250 * SS
    d.text((tx, 52 * SS), "ЭКОГРАД", font=name_font, fill=name_c)
    d.text((tx + 4 * SS, 172 * SS), "вторсырьё · переработка", font=tag_font, fill=tag_c)

    img = img.resize((W, H), Image.LANCZOS)
    path = os.path.join(OUT, f"ecograd-{variant}.png")
    img.save(path)
    print("ok ->", path)

build("light")
build("dark")
