#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Графики БЕЗ названий компаний — для презентации. Кладёт PNG в charts-anon/."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "charts-anon")
os.makedirs(OUT, exist_ok=True)

for cand in ["DejaVu Sans", "Arial", "Helvetica", "Geneva"]:
    if any(cand.lower() in f.name.lower() for f in font_manager.fontManager.ttflist):
        rcParams["font.family"] = cand
        break
rcParams["axes.unicode_minus"] = False

data = json.load(open(os.path.join(BASE, "data.json"), encoding="utf-8"))
months, rows = data["months"], data["rows"]

# Правки цен ТОЛЬКО для презентации — из pres-overrides.json (data.json не трогаем).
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

def fmt(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")

# Профессиональные марки макулатуры (ГОСТ)
GRADES = {"Картон": "5Б", "Архив": "7Б1", "книга": "7Б3", "газета": "8В"}
def label(prod):
    g = GRADES.get(prod)
    return f"{prod} (МС-{g})" if g else prod

x = list(range(len(months)))

def style_ax(ax):
    ax.grid(True, axis="y", linestyle="--", linewidth=0.5, color="#e5e7eb")
    ax.set_xticks(x)
    ax.set_xticklabels(months, rotation=45, ha="right", fontsize=8)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)

# 1) Обзор — подписи только по виду продукции
fig, ax = plt.subplots(figsize=(13, 7))
cmap = plt.get_cmap("tab20")
for i, r in enumerate(rows):
    ax.plot(x, r["prices"], marker="o", ms=3, lw=1.6, color=cmap(i % 20), label=label(r["product"]))
style_ax(ax)
ax.set_title("Динамика цен по всем позициям, май.25 — май.26 (₽/кг)", fontsize=13, fontweight="bold")
ax.set_ylabel("Цена, ₽")
ax.legend(fontsize=8, ncol=2, loc="upper left", framealpha=0.9)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "00-overview.png"), dpi=130)
plt.close(fig)

# 2) Рейтинг — без компаний
sr = sorted(rows, key=lambda r: r["pct"])
fig, ax = plt.subplots(figsize=(10, 7))
labels = [label(r["product"]) for r in sr]
vals = [r["pct"] for r in sr]
colors = ["#16a34a" if v > 0 else "#dc2626" if v < 0 else "#94a3b8" for v in vals]
bars = ax.barh(labels, vals, color=colors)
ax.axvline(0, color="#334155", lw=0.8)
ax.set_title("Изменение цены за год (май.25 → май.26), %", fontsize=13, fontweight="bold")
ax.bar_label(bars, labels=[f"{v:+.0f}%" for v in vals], padding=4, fontsize=9)
ax.tick_params(labelsize=9)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "01-movers-yoy.png"), dpi=130)
plt.close(fig)

# 3) По каждой позиции — заголовок только вид продукции
for i, r in enumerate(rows):
    fig, ax = plt.subplots(figsize=(8, 4))
    up = r["delta"] > 0
    col = "#16a34a" if up else "#dc2626" if r["delta"] < 0 else "#64748b"
    ax.plot(x, r["prices"], marker="o", ms=5, lw=2, color=col)
    ax.fill_between(x, r["prices"], min(r["prices"]) * 0.95, alpha=0.08, color=col)
    for xi, yi in zip(x, r["prices"]):
        ax.annotate(fmt(yi), (xi, yi), textcoords="offset points", xytext=(0, 6),
                    ha="center", fontsize=7, color="#475569")
    style_ax(ax)
    sign = "▲" if up else "▼" if r["delta"] < 0 else "="
    ax.set_title(f'{label(r["product"])}   {sign} {r["pct"]:+.0f}% за год', fontsize=12, fontweight="bold", color=col)
    ax.set_ylabel("₽/кг")
    fig.tight_layout()
    safe = r["product"].replace(" ", "_").replace("(", "").replace(")", "").replace(".", "")
    fig.savefig(os.path.join(OUT, f"{i+2:02d}-{safe}.png"), dpi=120)
    plt.close(fig)

print("Готово ->", OUT, f"({len(rows)+2} PNG без названий компаний)")
