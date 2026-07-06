#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Фоновые изображения для презентации в эко-тематике вторсырья."""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "bg")
os.makedirs(OUT, exist_ok=True)
W, H = 1600, 900
random.seed(7)

def vgrad(c1, c2, diag=True):
    y = np.linspace(0, 1, H)
    if diag:
        x = np.linspace(0, 1, W)
        gx, gy = np.meshgrid(x, y)
        g = (gx * 0.6 + gy * 0.4)
    else:
        g = np.repeat(y[:, None], W, axis=1)
    g = g[..., None]
    a = (np.array(c1) * (1 - g) + np.array(c2) * g).astype("uint8")
    return Image.fromarray(a, "RGB").convert("RGBA")

def leaf(s, color, alpha, angle):
    im = Image.new("RGBA", (s * 3, s * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = cy = s * 1.5
    d.ellipse([cx - s * 0.42, cy - s, cx + s * 0.42, cy + s], fill=color + (alpha,))
    d.line([cx, cy - s * 0.85, cx, cy + s * 0.85], fill=color + (min(255, alpha + 40),),
           width=max(1, s // 16))
    return im.rotate(angle, resample=Image.BICUBIC, center=(cx, cy))

def ring(s, color, alpha, width):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad = width
    d.arc([pad, pad, s - pad, s - pad], start=10, end=300, fill=color + (alpha,), width=width)
    return im

def scatter(base, motifs):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for m, (x, y) in motifs:
        layer.alpha_composite(m, (int(x - m.width / 2), int(y - m.height / 2)))
    layer = layer.filter(ImageFilter.GaussianBlur(0.6))
    return Image.alpha_composite(base, layer)

# ---------- ТЁМНЫЙ фон (титул / разделители) ----------
def dark_bg(path, seed):
    random.seed(seed)
    bg = vgrad((11, 56, 24), (31, 107, 42))           # глубокий зелёный → зелёный
    light = (165, 214, 167)                            # светло-зелёный для мотивов
    lime = (139, 195, 74)
    motifs = []
    # крупные мягкие листья в углах
    clusters = [(1380, 170), (1480, 380), (1280, 320), (160, 760), (320, 840), (90, 600)]
    for (x, y) in clusters:
        s = random.randint(150, 240)
        motifs.append((leaf(s, light, random.randint(28, 46), random.randint(0, 360)), (x, y)))
    # кольца «переработки»
    for _ in range(4):
        s = random.randint(180, 340)
        r = ring(s, lime, random.randint(22, 40), random.randint(8, 16))
        motifs.append((r, (random.randint(200, 1400), random.randint(120, 780))))
    img = scatter(bg, motifs)
    img.convert("RGB").save(path, quality=92)
    print("ok ->", path)

# ---------- СВЕТЛЫЙ фон (контент) ----------
def light_bg(path):
    bg = vgrad((255, 255, 255), (233, 245, 234))       # белый → мятный
    green = (76, 175, 80)
    motifs = []
    # Узор ТОЛЬКО внизу слайда — верх (заголовок + логотип) остаётся чистым.
    for (x, y) in [(120, 840), (250, 880), (1480, 850), (1360, 880)]:
        s = random.randint(120, 175)
        motifs.append((leaf(s, green, random.randint(8, 12), random.randint(0, 360)), (x, y)))
    for (x, y) in [(700, 900), (1050, 880)]:
        s = random.randint(180, 240)
        motifs.append((ring(s, green, random.randint(7, 11), 10), (x, y)))
    img = scatter(bg, motifs)
    img.convert("RGB").save(path, quality=92)
    print("ok ->", path)

dark_bg(os.path.join(OUT, "bg-title.png"), 7)
dark_bg(os.path.join(OUT, "bg-divider.png"), 21)
light_bg(os.path.join(OUT, "bg-content.png"))
