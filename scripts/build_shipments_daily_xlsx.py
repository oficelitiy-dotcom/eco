#!/usr/bin/env python3
"""Дневной отчёт «Отгрузки сырья за <дата>»: куда (покупатель) · сырьё · вес · сумма.
Источник — DEFAULT_SHIPMENTS из src/app/office/page.tsx. Дата — REPORT_DATE."""
import openpyxl, os, re, shutil
from collections import defaultdict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

REPORT_FROM = "2026-07-14"                # начало диапазона (пусто = один день REPORT_DATE)
REPORT_DATE = "2026-07-14"                # конец диапазона
home = os.path.expanduser("~")
_d = REPORT_DATE[8:] + "." + REPORT_DATE[5:7] + "." + REPORT_DATE[:4]
_df = REPORT_FROM[8:] + "." + REPORT_FROM[5:7] + "." + REPORT_FROM[:4]
_RANGE = REPORT_FROM != REPORT_DATE
OUT = home + (f"/Downloads/Отгрузки сырья — {_df}–{_d}.xlsx" if _RANGE else f"/Downloads/Отгрузки сырья — {_d}.xlsx")

# --- закупочные цены с доски Кристины (transit-kristina): (дата, сырьё, вес) -> buy ---
def nrm(s): return re.sub(r"\s+", " ", str(s).strip().lower().replace("ё", "е"))
bcode = open("src/app/transit-kristina/page.tsx", encoding="utf-8").read()
bpat = re.compile(r"date: '([^']+)',[^}]*?material: '([^']*)',\s*weight: ([\d.]+),(?:\s*buyWeight: [\d.]+,)?\s*buy: ([\d.]+)")
buy_lut = {}; buy_lut_dw = {}
for m in bpat.finditer(bcode):
    bd, bmat, bw, bb = m.groups()
    buy_lut.setdefault((bd, nrm(bmat), float(bw)), float(bb))
    buy_lut_dw.setdefault((bd, float(bw)), float(bb))   # фолбэк: дата+вес (когда сырьё названо по-разному)

# --- парсинг отгрузок ---
code = open("src/app/office/page.tsx", encoding="utf-8").read()
seg = code[code.index("const DEFAULT_SHIPMENTS"):code.index("\n]", code.index("const DEFAULT_SHIPMENTS"))]
pat = re.compile(r"date: '([^']+)',\s*supplier: '[^']*',\s*counterparty: '([^']*)',\s*fraction: '([^']*)',\s*vehicle: '([^']*)',\s*transitPrice: ([\d.-]+),\s*weight: ([\d.]+),\s*price: ([\d.]+),\s*amount: ([^,}\n]+)")
def amt(e):
    e = e.strip(); m = re.match(r"Math\.round\(\s*([\d.]+)\s*\*\s*([\d.]+)\s*\)", e)
    if m: return round(float(m.group(1)) * float(m.group(2)))
    try: return int(float(e))
    except: return 0
rows = []
for m in pat.finditer(seg):
    d, cp, fr, veh, tp, w, pr, am = m.groups()
    if REPORT_FROM <= d <= REPORT_DATE:
        veh2 = (f"{d[8:]}.{d[5:7]} · {veh}" if _RANGE else veh)   # в диапазоне — префикс даты
        wv = float(w); tpv = float(tp); prv = float(pr)
        buy = buy_lut.get((d, nrm(fr), wv))                       # закупка с доски
        if buy is None: buy = buy_lut_dw.get((d, wv))             # фолбэк по дате+весу
        prof_our = round((prv - tpv) * wv)                        # прибыль нашего учёта = (завод − транзит) × вес
        prof_tr = round((tpv - buy) * wv) if buy is not None else None   # прибыль транзита = (транзит − закупка) × вес
        rows.append({"buyer": cp, "fr": fr, "veh": veh2, "w": wv, "pr": prv, "amt": amt(am),
                     "p_our": prof_our, "p_tr": prof_tr})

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
NC = 7; LASTC = "G"
BLUE = "1D4ED8"
ws.merge_cells(f"A1:{LASTC}1")
c = ws.cell(1, 1, "ОТГРУЗКИ СЫРЬЯ — ООО «ЭКОГРАД»"); c.font = Font(bold=True, size=15, color="FFFFFF")
c.alignment = Alignment(horizontal="center", vertical="center")
for j in range(1, NC + 1): ws.cell(1, j).fill = PatternFill("solid", fgColor=G_HEAD)
ws.row_dimensions[1].height = 30
ws.merge_cells(f"A2:{LASTC}2")
c = ws.cell(2, 1, ("за " + date_ru(REPORT_FROM) + " — " + date_ru(REPORT_DATE)) if _RANGE else ("за " + date_ru(REPORT_DATE))); c.font = Font(bold=True, size=12, color=G_DARK)
c.alignment = Alignment(horizontal="center"); ws.row_dimensions[2].height = 20

# шапка
hr = 4
for j, h in enumerate(["Покупатель", "Сырьё", "Акт / машина", "Вес", "Сумма", "Прибыль транзита", "Прибыль наш учёт"], 1):
    cc = ws.cell(hr, j, h); cc.font = Font(bold=True, color="FFFFFF", size=10.5)
    cc.fill = PatternFill("solid", fgColor=G_DARK); cc.border = bd
    cc.alignment = Alignment(horizontal="left" if j <= 3 else "right", vertical="center", wrap_text=True)
ws.row_dimensions[hr].height = 30

def pcell(rr, col, val):   # ячейка прибыли (— если нет закупки)
    cc = ws.cell(rr, col, val if val is not None else "—"); cc.border = bd
    cc.number_format = RUB; cc.alignment = Alignment(horizontal="right"); cc.font = Font(size=10, color=BLUE)
    return cc

r = hr + 1; gw = gs = gptr = gpour = 0
for buyer in sorted(by, key=lambda b: -sum(x["amt"] for x in by[b])):
    items = sorted(by[buyer], key=lambda x: (x["fr"], -x["w"]))
    bw = sum(x["w"] for x in items); bs = sum(x["amt"] for x in items)
    bptr = sum((x["p_tr"] or 0) for x in items); bpour = sum(x["p_our"] for x in items)
    gw += bw; gs += bs; gptr += bptr; gpour += bpour
    for i, x in enumerate(items):
        a = ws.cell(r, 1, buyer if i == 0 else ""); a.border = bd; a.font = Font(bold=(i == 0), color=G_DARK)
        ws.cell(r, 2, x["fr"]).border = bd
        ws.cell(r, 3, x["veh"]).border = bd
        cw = ws.cell(r, 4, round(x["w"])); cw.number_format = KG; cw.alignment = Alignment(horizontal="right"); cw.border = bd
        cs = ws.cell(r, 5, x["amt"]); cs.number_format = RUB; cs.alignment = Alignment(horizontal="right"); cs.border = bd
        pcell(r, 6, x["p_tr"]); pcell(r, 7, x["p_our"])
        for j in range(2, 4): ws.cell(r, j).font = Font(size=10, color="374151")
        r += 1
    # подытог покупателя
    a = ws.cell(r, 1, f"Итого {buyer}"); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
    cw = ws.cell(r, 4, round(bw)); cs = ws.cell(r, 5, round(bs)); ct = ws.cell(r, 6, round(bptr)); co = ws.cell(r, 7, round(bpour))
    for cc in (a, ws.cell(r, 2), ws.cell(r, 3), cw, cs, ct, co):
        cc.fill = PatternFill("solid", fgColor=G_HL); cc.border = bd; cc.font = Font(bold=True, color=G_DARK)
    cw.number_format = KG; cs.number_format = ct.number_format = co.number_format = RUB
    cw.alignment = cs.alignment = ct.alignment = co.alignment = Alignment(horizontal="right"); a.alignment = Alignment(horizontal="left")
    r += 1

# ВСЕГО
a = ws.cell(r, 1, "ВСЕГО ОТГРУЖЕНО"); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
cw = ws.cell(r, 4, round(gw)); cs = ws.cell(r, 5, round(gs)); ct = ws.cell(r, 6, round(gptr)); co = ws.cell(r, 7, round(gpour))
for cc in (a, ws.cell(r, 2), ws.cell(r, 3), cw, cs, ct, co):
    cc.fill = PatternFill("solid", fgColor=G_DARK); cc.font = Font(bold=True, color="FFFFFF", size=12); cc.border = bd
cw.number_format = KG; cs.number_format = ct.number_format = co.number_format = RUB
cw.alignment = cs.alignment = ct.alignment = co.alignment = Alignment(horizontal="right"); a.alignment = Alignment(horizontal="left")
ws.row_dimensions[r].height = 24

for col, w in zip("ABCDEFG", [22, 16, 18, 13, 15, 15, 15]): ws.column_dimensions[col].width = w
ws.freeze_panes = "A5"
wb.save(OUT)
MNOM = ["", "январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]
DAILY = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[int(REPORT_DATE[5:7])]}")
os.makedirs(DAILY, exist_ok=True); shutil.copy2(OUT, os.path.join(DAILY, os.path.basename(OUT)))

# дата файла = дате цикла «на утро» (день данных +1)
_cd = __import__("datetime").date(int(REPORT_DATE[:4]),int(REPORT_DATE[5:7]),int(REPORT_DATE[8:10]))+__import__("datetime").timedelta(days=1)
_cyc_ts = __import__("time").mktime((_cd.year,_cd.month,_cd.day,12,0,0,0,0,-1))
os.utime(os.path.join(DAILY, os.path.basename(OUT)), (_cyc_ts,_cyc_ts))
_nmatch = sum(1 for x in rows if x["p_tr"] is not None)
print("OK:", os.path.basename(OUT), f"| отгрузок {len(rows)}, всего {round(gw):,} кг, {round(gs):,} ₽".replace(",", " "))
print(f"   прибыль транзита: {round(gptr):,} ₽ | прибыль наш учёт: {round(gpour):,} ₽ | закупка с доски: {_nmatch}/{len(rows)}".replace(",", " "))
for b in sorted(by, key=lambda b: -sum(x['amt'] for x in by[b])):
    print(f"   {b}: {round(sum(x['w'] for x in by[b])):,} кг".replace(",", " "))
