#!/usr/bin/env python3
"""Рендер xlsx-отчёта (стиль ЭКОГРАД) в PDF (A4 альбомная, с пагинацией) для печати.
Использование: python3 scripts/xlsx_to_pdf.py "<путь.xlsx>" [имя_листа] [out.pdf]
"""
import sys, openpyxl, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

SRC = sys.argv[1]
SHEET = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else None
OUT = sys.argv[3] if len(sys.argv) > 3 else "/tmp/report.pdf"

GREEN="#166534"; DARK="#14532D"; ALT="#F0FDF4"; HL="#DCFCE7"; GREY="#6B7280"
HEADER_KEYS = ("Перевозчик", "Контрагент", "Поставщик")
CUR_KEYS = ("долг", "сумма", "разниц", "рейсам", "аванс", "оплат", "₽")

wb = openpyxl.load_workbook(SRC, data_only=True)
ws = wb[SHEET] if SHEET else wb[wb.sheetnames[0]]
rows = [list(r) for r in ws.iter_rows(values_only=True)]

title = next((str(c) for c in rows[0] if c), "ОТЧЁТ") if rows else "ОТЧЁТ"
date_sub = ""
for r in rows[:4]:
    for c in r:
        if isinstance(c, str) and ("на " in c or "Дата отчёта" in c):
            date_sub = c.strip()
hidx = next((i for i, r in enumerate(rows) if any(isinstance(c, str) and c.strip() in HEADER_KEYS for c in r)), 0)
header = [("" if c is None else str(c)) for c in rows[hidx]]
ncol = max((i + 1 for i, c in enumerate(header) if c.strip()), default=len(header))
header = header[:ncol]
cur_cols = {j for j, h in enumerate(header) if any(k in h.lower() for k in CUR_KEYS)}

def fmt(v, j):
    if v is None or v == "":
        return ""
    if isinstance(v, (int, float)):
        s = f"{v:,.0f}".replace(",", " ")
        return (("+" + s if v > 0 else s) if "разниц" in header[j].lower() else (s + " ₽" if j in cur_cols else s))
    return str(v)

# строки данных
data = []
for r in rows[hidx + 1:]:
    cells = [("" if c is None else c) for c in r[:ncol]]
    if not any(str(c).strip() for c in cells):
        continue
    first = str(cells[0]).strip()
    rest_empty = not any(str(c).strip() for c in cells[1:])
    kind = "total" if first.upper().startswith(("ИТОГО", "ВСЕГО")) else ("section" if rest_empty and first == first.upper() and len(first) > 2 else "data")
    data.append((kind, cells))

PER = 30
pages = [data[i:i + PER] for i in range(0, len(data), PER)] or [[]]
widths = []
for j in range(ncol):
    col = chr(ord("A") + j)
    w = ws.column_dimensions[col].width if col in ws.column_dimensions and ws.column_dimensions[col].width else 14
    widths.append(w)
tot = sum(widths); widths = [w / tot for w in widths]

with PdfPages(OUT) as pdf:
    for pi, page in enumerate(pages):
        fig, ax = plt.subplots(figsize=(11.69, 8.27)); ax.axis("off")
        ax.text(0.5, 1.0, title, ha="center", va="top", fontsize=15, fontweight="bold", color=DARK, transform=ax.transAxes)
        sub = f"ООО «ЭКОГРАД» · {date_sub}" + (f"   стр. {pi+1}/{len(pages)}" if len(pages) > 1 else "")
        ax.text(0.5, 0.965, sub, ha="center", va="top", fontsize=8.5, color=GREY, style="italic", transform=ax.transAxes)
        cells = [[fmt(c, j) for j, c in enumerate(row)] for _, row in page]
        if not cells:
            cells = [["" for _ in range(ncol)]]
        t = ax.table(cellText=cells, colLabels=header, colWidths=widths, loc="center", bbox=[0, 0, 1, 0.94], cellLoc="left")
        t.auto_set_font_size(False); t.set_fontsize(8)
        for (ri, ci), cell in t.get_celld().items():
            cell.set_edgecolor("#D1FAE5"); cell.set_linewidth(0.5); cell.set_height(0.046)
            if ri == 0:
                cell.set_facecolor(GREEN); cell.get_text().set_color("white"); cell.get_text().set_fontweight("bold")
                cell.get_text().set_ha("right" if ci in cur_cols else "left")
                continue
            kind = page[ri - 1][0]
            if kind == "section":
                cell.set_facecolor(GREEN); cell.get_text().set_color("white"); cell.get_text().set_fontweight("bold")
            elif kind == "total":
                cell.set_facecolor(DARK); cell.get_text().set_color("white"); cell.get_text().set_fontweight("bold")
                if ci in cur_cols: cell.get_text().set_ha("right")
            else:
                cell.set_facecolor(ALT if ri % 2 else "white")
                if ci == 0: cell.get_text().set_fontweight("bold"); cell.get_text().set_color(DARK)
                elif ci in cur_cols: cell.get_text().set_ha("right"); cell.get_text().set_color("#374151")
                else: cell.get_text().set_color(GREY)
        pdf.savefig(fig, bbox_inches="tight"); plt.close(fig)
print("PDF:", OUT, "| страниц:", len(pages), "| строк:", len(data))
