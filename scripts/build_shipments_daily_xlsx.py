#!/usr/bin/env python3
"""Дневной отчёт «Отгрузки сырья за <дата>»: куда (покупатель) · сырьё · вес · сумма.
Источник — DEFAULT_SHIPMENTS из src/app/office/page.tsx. Дата — REPORT_DATE."""
import openpyxl, os, re, shutil
from collections import defaultdict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

REPORT_FROM = "2026-07-02"                # начало диапазона (пусто = один день REPORT_DATE)
REPORT_DATE = "2026-07-02"                # конец диапазона
home = os.path.expanduser("~")
_d = REPORT_DATE[8:] + "." + REPORT_DATE[5:7] + "." + REPORT_DATE[:4]
_df = REPORT_FROM[8:] + "." + REPORT_FROM[5:7] + "." + REPORT_FROM[:4]
_RANGE = REPORT_FROM != REPORT_DATE
OUT = home + (f"/Downloads/Отгрузки сырья — {_df}–{_d}.xlsx" if _RANGE else f"/Downloads/Отгрузки сырья — {_d}.xlsx")

# --- парсинг отгрузок ---
code = open("src/app/office/page.tsx", encoding="utf-8").read()
seg = code[code.index("const DEFAULT_SHIPMENTS"):code.index("\n]", code.index("const DEFAULT_SHIPMENTS"))]
pat = re.compile(r"date: '([^']+)',\s*supplier: '[^']*',\s*counterparty: '([^']*)',\s*fraction: '([^']*)',\s*vehicle: '([^']*)',\s*transitPrice: [\d.-]+,\s*weight: ([\d.]+),\s*price: ([\d.]+),\s*amount: ([^,}\n]+)")
def amt(e):
    e = e.strip(); m = re.match(r"Math\.round\(\s*([\d.]+)\s*\*\s*([\d.]+)\s*\)", e)
    if m: return round(float(m.group(1)) * float(m.group(2)))
    try: return int(float(e))
    except: return 0
rows = []
for m in pat.finditer(seg):
    d, cp, fr, veh, w, pr, am = m.groups()
    if REPORT_FROM <= d <= REPORT_DATE:
        veh2 = (f"{d[8:]}.{d[5:7]} · {veh}" if _RANGE else veh)   # в диапазоне — префикс даты
        rows.append({"buyer": cp, "fr": fr, "veh": veh2, "w": float(w), "pr": float(pr), "amt": amt(am)})

# группировка по покупателю
by = defaultdict(list)
for r in rows: by[r["buyer"]].append(r)

# --- стили ---
G_HEAD, G_DARK, G_LITE, G_HL = "166534", "14532D", "ECFDF5", "DCFCE7"
RUB = '#,##0" ₽"'; KG = '#,##0" кг"'
thin = Side(style="thin", color="D1FAE5"); bd = Border(thin, thin, thin, thin)
MON = ["", "января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
def date_ru(iso): y, m, dd = iso.split("-"); return f"{int(dd)} {MON[int(m)]} {y} г."

wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Отгрузки"; ws.sheet_view.showGridLines = False
NC = 5
ws.merge_cells("A1:E1")
c = ws.cell(1, 1, "ОТГРУЗКИ СЫРЬЯ — ООО «ЭКОГРАД»"); c.font = Font(bold=True, size=15, color="FFFFFF")
c.alignment = Alignment(horizontal="center", vertical="center")
for j in range(1, NC + 1): ws.cell(1, j).fill = PatternFill("solid", fgColor=G_HEAD)
ws.row_dimensions[1].height = 30
ws.merge_cells("A2:E2")
c = ws.cell(2, 1, ("за " + date_ru(REPORT_FROM) + " — " + date_ru(REPORT_DATE)) if _RANGE else ("за " + date_ru(REPORT_DATE))); c.font = Font(bold=True, size=12, color=G_DARK)
c.alignment = Alignment(horizontal="center"); ws.row_dimensions[2].height = 20

# шапка
hr = 4
for j, h in enumerate(["Покупатель", "Сырьё", "Акт / машина", "Вес", "Сумма"], 1):
    cc = ws.cell(hr, j, h); cc.font = Font(bold=True, color="FFFFFF", size=10.5)
    cc.fill = PatternFill("solid", fgColor=G_DARK); cc.border = bd
    cc.alignment = Alignment(horizontal="left" if j <= 3 else "right", vertical="center")
ws.row_dimensions[hr].height = 22

r = hr + 1; gw = gs = 0
for buyer in sorted(by, key=lambda b: -sum(x["amt"] for x in by[b])):
    items = sorted(by[buyer], key=lambda x: (x["fr"], -x["w"]))
    bw = sum(x["w"] for x in items); bs = sum(x["amt"] for x in items); gw += bw; gs += bs
    for i, x in enumerate(items):
        a = ws.cell(r, 1, buyer if i == 0 else ""); a.border = bd; a.font = Font(bold=(i == 0), color=G_DARK)
        ws.cell(r, 2, x["fr"]).border = bd
        ws.cell(r, 3, x["veh"]).border = bd
        cw = ws.cell(r, 4, round(x["w"])); cw.number_format = KG; cw.alignment = Alignment(horizontal="right"); cw.border = bd
        cs = ws.cell(r, 5, x["amt"]); cs.number_format = RUB; cs.alignment = Alignment(horizontal="right"); cs.border = bd
        for j in range(2, 4): ws.cell(r, j).font = Font(size=10, color="374151")
        r += 1
    # подытог покупателя
    a = ws.cell(r, 1, f"Итого {buyer}"); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
    cw = ws.cell(r, 4, round(bw)); cs = ws.cell(r, 5, round(bs))
    for cc in (a, ws.cell(r, 2), ws.cell(r, 3), cw, cs):
        cc.fill = PatternFill("solid", fgColor=G_HL); cc.border = bd; cc.font = Font(bold=True, color=G_DARK)
    cw.number_format = KG; cs.number_format = RUB
    cw.alignment = cs.alignment = Alignment(horizontal="right"); a.alignment = Alignment(horizontal="left")
    r += 1

# ВСЕГО
a = ws.cell(r, 1, "ВСЕГО ОТГРУЖЕНО"); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
cw = ws.cell(r, 4, round(gw)); cs = ws.cell(r, 5, round(gs))
for cc in (a, ws.cell(r, 2), ws.cell(r, 3), cw, cs):
    cc.fill = PatternFill("solid", fgColor=G_DARK); cc.font = Font(bold=True, color="FFFFFF", size=12); cc.border = bd
cw.number_format = KG; cs.number_format = RUB
cw.alignment = cs.alignment = Alignment(horizontal="right"); a.alignment = Alignment(horizontal="left")
ws.row_dimensions[r].height = 24

for col, w in zip("ABCDE", [22, 16, 18, 13, 15]): ws.column_dimensions[col].width = w
ws.freeze_panes = "A5"
wb.save(OUT)
MNOM = ["", "январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]
DAILY = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[int(REPORT_DATE[5:7])]}")
os.makedirs(DAILY, exist_ok=True); shutil.copy2(OUT, os.path.join(DAILY, os.path.basename(OUT)))

# дата файла = дате цикла «на утро» (день данных +1)
_cd = __import__("datetime").date(int(REPORT_DATE[:4]),int(REPORT_DATE[5:7]),int(REPORT_DATE[8:10]))+__import__("datetime").timedelta(days=1)
_cyc_ts = __import__("time").mktime((_cd.year,_cd.month,_cd.day,12,0,0,0,0,-1))
os.utime(os.path.join(DAILY, os.path.basename(OUT)), (_cyc_ts,_cyc_ts))
print("OK:", os.path.basename(OUT), f"| отгрузок {len(rows)}, всего {round(gw):,} кг, {round(gs):,} ₽".replace(",", " "))
for b in sorted(by, key=lambda b: -sum(x['amt'] for x in by[b])):
    print(f"   {b}: {round(sum(x['w'] for x in by[b])):,} кг".replace(",", " "))
