#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генерация аналитики цен: CSV, XLSX (с подсветкой) и PNG-графики из data.json."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams

BASE = os.path.dirname(os.path.abspath(__file__))
CHARTS = os.path.join(BASE, "charts")
os.makedirs(CHARTS, exist_ok=True)

# Кириллический шрифт для графиков (DejaVu Sans — есть и кириллица, и знак ₽)
for cand in ["DejaVu Sans", "Arial", "Helvetica", "Geneva"]:
    if any(cand.lower() in f.name.lower() for f in font_manager.fontManager.ttflist):
        rcParams["font.family"] = cand
        break
rcParams["axes.unicode_minus"] = False

data = json.load(open(os.path.join(BASE, "data.json"), encoding="utf-8"))
months = data["months"]
rows = data["rows"]

def fmt(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")

# ---------- расчёт метрик ----------
for r in rows:
    p = r["prices"]
    r["first"], r["last"] = p[0], p[-1]
    r["delta"] = round(p[-1] - p[0], 2)
    r["pct"] = round((p[-1] - p[0]) / p[0] * 100, 1) if p[0] else 0.0
    r["min"], r["max"] = min(p), max(p)
    r["amp"] = round((r["max"] - r["min"]) / r["min"] * 100, 1) if r["min"] else 0.0

# ---------- CSV (UTF-8 BOM + ; — для русского Excel) ----------
csv_path = os.path.join(BASE, "prices-analytics.csv")
with open(csv_path, "w", encoding="utf-8-sig") as f:
    head = ["Покупатель", "Вид продукции"] + months + ["май.25", "май.26", "Δ год", "% год", "min", "max", "размах %"]
    f.write(";".join(head) + "\n")
    for r in rows:
        cells = [r["buyer"], r["product"]] + [fmt(x) for x in r["prices"]]
        cells += [fmt(r["first"]), fmt(r["last"]), fmt(r["delta"]),
                  f'{fmt(r["pct"])}%', fmt(r["min"]), fmt(r["max"]), f'{fmt(r["amp"])}%']
        f.write(";".join(cells) + "\n")
print("CSV  ->", csv_path)

# ---------- XLSX с подсветкой ----------
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Аналитика цен"

    GREEN = PatternFill("solid", fgColor="C8E6C9")   # рост
    RED   = PatternFill("solid", fgColor="FFCDD2")    # падение
    GREY  = PatternFill("solid", fgColor="ECEFF1")    # без изменений
    HEADF = PatternFill("solid", fgColor="1E293B")
    thin = Side(style="thin", color="E2E8F0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    head = ["Покупатель", "Вид продукции"] + months + ["май.25", "май.26", "Δ год", "% год", "min", "max", "размах %"]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF", size=10)
        c.fill = HEADF
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border

    for r in rows:
        row = [r["buyer"], r["product"]] + r["prices"] + [
            r["first"], r["last"], r["delta"], r["pct"] / 100, r["min"], r["max"], r["amp"] / 100]
        ws.append(row)
        ri = ws.max_row
        # подсветка строки по годовому изменению
        fill = GREEN if r["delta"] > 0 else RED if r["delta"] < 0 else GREY
        for ci in range(1, len(head) + 1):
            cell = ws.cell(row=ri, column=ci)
            cell.border = border
            cell.font = Font(size=10)
            if ci >= 3:
                cell.alignment = Alignment(horizontal="center")
        # колонки Δ/% красим всегда
        ws.cell(row=ri, column=len(head) - 3).fill = fill   # Δ год
        pct_cell = ws.cell(row=ri, column=len(head) - 2)
        pct_cell.fill = fill
        pct_cell.number_format = "0.0%"
        ws.cell(row=ri, column=len(head)).number_format = "0.0%"  # размах
        ws.cell(row=ri, column=1).font = Font(size=10, bold=True)

    ws.freeze_panes = "C2"
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 16
    for ci in range(3, len(head) + 1):
        ws.column_dimensions[get_column_letter(ci)].width = 9
    ws.row_dimensions[1].height = 30

    xlsx_path = os.path.join(BASE, "prices-analytics.xlsx")
    wb.save(xlsx_path)
    print("XLSX ->", xlsx_path)
except Exception as e:
    print("XLSX skipped:", e)

# ---------- ГРАФИКИ ----------
x = list(range(len(months)))

def style_ax(ax):
    ax.grid(True, axis="y", linestyle="--", linewidth=0.5, color="#e5e7eb")
    ax.set_xticks(x)
    ax.set_xticklabels(months, rotation=45, ha="right", fontsize=8)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)

# 1) Сводный график — все позиции
fig, ax = plt.subplots(figsize=(13, 7))
cmap = plt.get_cmap("tab20")
for i, r in enumerate(rows):
    ax.plot(x, r["prices"], marker="o", ms=3, lw=1.6, color=cmap(i % 20),
            label=f'{r["product"]} ({r["buyer"]})' if r["buyer"] != "—" else r["product"])
style_ax(ax)
ax.set_title("Динамика цен по всем позициям, май.25 — май.26 (₽/кг)", fontsize=13, fontweight="bold")
ax.set_ylabel("Цена, ₽")
ax.legend(fontsize=7, ncol=2, loc="upper left", framealpha=0.9)
fig.tight_layout()
fig.savefig(os.path.join(CHARTS, "00-overview.png"), dpi=130)
plt.close(fig)

# 2) Топ движений — год к году (горизонтальный бар)
sr = sorted(rows, key=lambda r: r["pct"])
fig, ax = plt.subplots(figsize=(10, 7))
labels = [f'{r["product"]}\n{r["buyer"]}' if r["buyer"] != "—" else r["product"] for r in sr]
vals = [r["pct"] for r in sr]
colors = ["#16a34a" if v > 0 else "#dc2626" if v < 0 else "#94a3b8" for v in vals]
bars = ax.barh(labels, vals, color=colors)
ax.axvline(0, color="#334155", lw=0.8)
ax.set_title("Изменение цены за год (май.25 → май.26), %", fontsize=13, fontweight="bold")
ax.bar_label(bars, labels=[f"{v:+.0f}%" for v in vals], padding=4, fontsize=9)
ax.tick_params(labelsize=8)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(CHARTS, "01-movers-yoy.png"), dpi=130)
plt.close(fig)

# 3) Индивидуальные графики по каждой позиции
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
    title = r["product"] if r["buyer"] == "—" else f'{r["product"]} — {r["buyer"]}'
    ax.set_title(f'{title}   {sign} {r["pct"]:+.0f}% за год', fontsize=12, fontweight="bold", color=col)
    ax.set_ylabel("₽/кг")
    fig.tight_layout()
    safe = r["product"].replace(" ", "_").replace("(", "").replace(")", "").replace(".", "")
    fig.savefig(os.path.join(CHARTS, f"{i+2:02d}-{safe}.png"), dpi=120)
    plt.close(fig)

print("Charts ->", CHARTS, f"({len(rows)+2} PNG)")

# ---------- TS data-модуль для страницы ----------
ts = os.path.join(BASE, "..", "src", "lib", "price-analytics-data.ts")
with open(ts, "w", encoding="utf-8") as f:
    f.write("// АВТОГЕНЕРАЦИЯ из price-analytics/data.json — правьте JSON и запускайте generate.py\n")
    f.write("export const MONTHS = " + json.dumps(months, ensure_ascii=False) + " as const\n\n")
    f.write("export interface PriceRow {\n  buyer: string\n  product: string\n  prices: number[]\n}\n\n")
    f.write("export const PRICE_ROWS: PriceRow[] = [\n")
    for r in rows:
        f.write(f'  {{ buyer: {json.dumps(r["buyer"], ensure_ascii=False)}, product: {json.dumps(r["product"], ensure_ascii=False)}, prices: {json.dumps(r["prices"])} }},\n')
    f.write("]\n")
print("TS   ->", os.path.normpath(ts))
