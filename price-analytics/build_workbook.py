#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собирает все 3 отчёта в один Excel и кладёт его на Рабочий стол."""
import json, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as XLImage

BASE = os.path.dirname(os.path.abspath(__file__))
CHARTS = os.path.join(BASE, "charts")
DESKTOP = os.path.expanduser("~/Desktop")
OUT = os.path.join(DESKTOP, "Аналитика_цен_май25-май26.xlsx")

data = json.load(open(os.path.join(BASE, "data.json"), encoding="utf-8"))
months, rows = data["months"], data["rows"]

for r in rows:
    p = r["prices"]
    r["first"], r["last"] = p[0], p[-1]
    r["delta"] = round(p[-1] - p[0], 2)
    r["pct"] = round((p[-1] - p[0]) / p[0], 4) if p[0] else 0.0
    r["min"], r["max"] = min(p), max(p)
    r["amp"] = round((r["max"] - r["min"]) / r["min"], 4) if r["min"] else 0.0

GREEN = PatternFill("solid", fgColor="C8E6C9")
RED   = PatternFill("solid", fgColor="FFCDD2")
GREY  = PatternFill("solid", fgColor="ECEFF1")
HEADF = PatternFill("solid", fgColor="1E293B")
CELLG = PatternFill("solid", fgColor="EAF7EC")
CELLR = PatternFill("solid", fgColor="FDECEC")
thin = Side(style="thin", color="E2E8F0")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()

# ===== ЛИСТ 1: Аналитика (матрица с поячеечной подсветкой) =====
ws = wb.active
ws.title = "Аналитика"
head = ["Покупатель", "Вид продукции"] + months + ["Δ год", "% год", "min", "max", "размах %"]
ws.append(head)
for c in ws[1]:
    c.font = Font(bold=True, color="FFFFFF", size=10)
    c.fill = HEADF
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = border

nmonths = len(months)
for r in rows:
    row = [r["buyer"], r["product"]] + r["prices"] + [r["delta"], r["pct"], r["min"], r["max"], r["amp"]]
    ws.append(row)
    ri = ws.max_row
    for ci in range(1, len(head) + 1):
        cell = ws.cell(row=ri, column=ci)
        cell.border = border
        cell.font = Font(size=10, bold=(ci == 1))
        if ci >= 3:
            cell.alignment = Alignment(horizontal="center")
    # поячеечная подсветка месяцев: рост/падение к предыдущему месяцу
    for j in range(nmonths):
        cell = ws.cell(row=ri, column=3 + j)
        if j > 0:
            d = r["prices"][j] - r["prices"][j - 1]
            if d > 0: cell.fill = CELLG
            elif d < 0: cell.fill = CELLR
    # колонки Δ / % — по году
    yfill = GREEN if r["delta"] > 0 else RED if r["delta"] < 0 else GREY
    ws.cell(row=ri, column=3 + nmonths).fill = yfill
    pc = ws.cell(row=ri, column=4 + nmonths); pc.fill = yfill; pc.number_format = "0.0%"
    ws.cell(row=ri, column=7 + nmonths).number_format = "0.0%"

ws.freeze_panes = "C2"
ws.column_dimensions["A"].width = 26
ws.column_dimensions["B"].width = 16
for ci in range(3, len(head) + 1):
    ws.column_dimensions[get_column_letter(ci)].width = 8.5
ws.row_dimensions[1].height = 30

# ===== ЛИСТ 2: Сводка (топ роста/падения за год) =====
ws2 = wb.create_sheet("Сводка")
ws2.append(["Рейтинг изменения цены за год (май.25 → май.26)"])
ws2["A1"].font = Font(bold=True, size=13)
ws2.append([])
h2 = ["Покупатель", "Вид продукции", "май.25", "май.26", "Δ", "% за год", "Тренд"]
ws2.append(h2)
for c in ws2[3]:
    c.font = Font(bold=True, color="FFFFFF", size=10); c.fill = HEADF
    c.alignment = Alignment(horizontal="center"); c.border = border
for r in sorted(rows, key=lambda x: x["pct"]):
    trend = "рост" if r["delta"] > 0 else "падение" if r["delta"] < 0 else "без изменений"
    ws2.append([r["buyer"], r["product"], r["first"], r["last"], r["delta"], r["pct"], trend])
    ri = ws2.max_row
    fill = GREEN if r["delta"] > 0 else RED if r["delta"] < 0 else GREY
    for ci in range(1, 8):
        cell = ws2.cell(row=ri, column=ci); cell.border = border; cell.font = Font(size=10)
        if ci >= 3: cell.alignment = Alignment(horizontal="center")
    ws2.cell(row=ri, column=6).number_format = "0.0%"
    for ci in (5, 6, 7): ws2.cell(row=ri, column=ci).fill = fill
ws2.column_dimensions["A"].width = 26
ws2.column_dimensions["B"].width = 16
for col in ("C", "D", "E", "F", "G"): ws2.column_dimensions[col].width = 11

# ===== ЛИСТ 3: Графики (вшитые PNG) =====
ws3 = wb.create_sheet("Графики")
ws3.sheet_view.showGridLines = False
anchor_row = 1
order = ["00-overview.png", "01-movers-yoy.png"] + sorted(
    [f for f in os.listdir(CHARTS) if f[0:2].isdigit() and int(f[0:2]) >= 2])
for fname in order:
    path = os.path.join(CHARTS, fname)
    if not os.path.exists(path): continue
    img = XLImage(path)
    # масштаб под лист
    scale = 760 / img.width
    img.width = int(img.width * scale); img.height = int(img.height * scale)
    ws3.add_image(img, f"A{anchor_row}")
    anchor_row += int(img.height / 18) + 3   # ~18px на строку + отступ

wb.save(OUT)
print("OK ->", OUT)
print("Размер:", round(os.path.getsize(OUT) / 1024, 1), "КБ")
