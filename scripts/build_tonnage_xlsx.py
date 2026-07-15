#!/usr/bin/env python3
"""Отчёт по тоннажу Транзита за месяц: план vs факт заехало по дням, недобор к суточной норме.
План (месячный): всего 1 500 000 кг (ББФ 1 200 000 + прочее 300 000). Норма/сутки = план ÷ рабочие дни.
Рабочие дни = пн–пт минус праздники (в июле 2026 праздников нет)."""
import openpyxl, os, re, datetime
from collections import defaultdict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# Ежедневный отчёт «на дату»: факт берём по REPORT_DATE включительно, имя файла — по дате.
REPORT_DATE = "2026-07-14"                # дата отчёта (на какой день формируем)
YEAR, MONTH = int(REPORT_DATE[:4]), int(REPORT_DATE[5:7])
PLAN_TOTAL, PLAN_BBF = 1_500_000, 1_200_000
PLAN_OTHER = PLAN_TOTAL - PLAN_BBF
HOLIDAYS = {datetime.date(2026, 6, 12)}   # День России
home = os.path.expanduser("~")
_dstr = REPORT_DATE[8:] + "." + REPORT_DATE[5:7] + "." + REPORT_DATE[:4]   # 19.06.2026
OUT = home + f"/Downloads/Тоннаж Транзит — {_dstr}.xlsx"

# --- рабочие дни месяца ---
def month_days(y, m):
    d = datetime.date(y, m, 1); out = []
    while d.month == m: out.append(d); d += datetime.timedelta(days=1)
    return out
def is_work(d): return d.weekday() < 5 and d not in HOLIDAYS
WORK = [d for d in month_days(YEAR, MONTH) if is_work(d)]
NWORK = len(WORK)
NORM_TOTAL = PLAN_TOTAL / NWORK
NORM_BBF = PLAN_BBF / NWORK
NORM_OTHER = PLAN_OTHER / NWORK

# --- факт из отгрузок приложения (supplier='Транзит') ---
def nk(s): return re.sub(r"[-\s]+", "", s.lower().replace("ё", "е"))
code = open("src/app/office/page.tsx", encoding="utf-8").read()
seg = code[code.index("const DEFAULT_SHIPMENTS"):code.index("\n]", code.index("const DEFAULT_SHIPMENTS"))]
pat = re.compile(r"date: '([^']+)',\s*supplier: '([^']*)',\s*counterparty: '([^']*)',\s*fraction: '([^']*)',\s*vehicle: '([^']*)',\s*transitPrice: [\d.-]+,\s*weight: ([\d.]+)")
bbf = defaultdict(float); oth = defaultdict(float); future = []
for m in pat.finditer(seg):
    d, sup, cp, fr, veh, w = m.groups(); w = float(w)
    if not d.startswith(f"{YEAR}-{MONTH:02d}"): continue
    if sup != "Транзит": continue
    if d > REPORT_DATE: future.append((d, cp, w)); continue  # даты после отчётной — не в факт
    if nk(cp) in (nk("ББФ"), nk("Экобрянск")): bbf[d] += w
    else: oth[d] += w

# --- стили ---
G_HEAD, G_DARK, G_LITE = "1B7A43", "0F5132", "E8F3EC"
RED, AMBER = "B91C1C", "B45309"
RUB = '#,##0" кг"'
bd = Border(*[Side(style="thin", color="D1D5DB")] * 4)
def ru(d): return d.strftime("%d.%m.%Y")
DOW = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Тоннаж Транзит"
ncols = 12
# баннер
ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
c = ws.cell(1, 1, f"ТОННАЖ ТРАНЗИТА — {['','ЯНВАРЬ','ФЕВРАЛЬ','МАРТ','АПРЕЛЬ','МАЙ','ИЮНЬ','ИЮЛЬ','АВГУСТ','СЕНТЯБРЬ','ОКТЯБРЬ','НОЯБРЬ','ДЕКАБРЬ'][MONTH]} {YEAR}  ·  на {_dstr}")
c.font = Font(bold=True, color="FFFFFF", size=15); c.alignment = Alignment(horizontal="left", vertical="center")
for j in range(1, ncols + 1): ws.cell(1, j).fill = PatternFill("solid", fgColor=G_HEAD)
ws.row_dimensions[1].height = 30
ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncols)
c = ws.cell(2, 1, f"План: всего {PLAN_TOTAL:,} кг (ББФ {PLAN_BBF:,} + прочее {PLAN_OTHER:,})  ·  рабочих дней {NWORK}  ·  норма/сутки: ББФ {round(NORM_BBF):,} кг, прочие {round(NORM_OTHER):,} кг, всего {round(NORM_TOTAL):,} кг".replace(",", " "))
c.font = Font(color=G_DARK, size=11, italic=True); ws.row_dimensions[2].height = 20

# шапка таблицы
hr = 4
heads = ["Дата", "День", "ББФ факт", "ББФ норма", "ББФ недобор", "Прочие факт", "Прочие норма", "Прочие недобор", "Всего факт", "Всего норма", "Всего недобор", "Накопл. недобор (всего)"]
for j, h in enumerate(heads, 1):
    cc = ws.cell(hr, j, h); cc.font = Font(bold=True, color="FFFFFF", size=10)
    cc.fill = PatternFill("solid", fgColor=G_DARK); cc.border = bd
    cc.alignment = Alignment(horizontal="center" if j <= 2 else "right", vertical="center", wrap_text=True)
ws.row_dimensions[hr].height = 30

last_data = REPORT_DATE
r = hr + 1
cum_net = 0
sum_bf = sum_of = 0
elapsed = 0
# идём по ВСЕМ дням месяца: рабочие дни показываем всегда, выходные — только если был факт
# (заезды в субботу/воскресенье засчитываются в факт, но норма по ним = 0)
for d in month_days(YEAR, MONTH):
    iso = d.isoformat()
    is_norm = is_work(d)                     # рабочий день (есть норма)
    fb = bbf.get(iso, 0); fo = oth.get(iso, 0); ftot = fb + fo
    if not is_norm and ftot == 0:            # выходной без заездов — не показываем
        continue
    is_past = iso <= last_data
    is_elapsed = is_past and (is_norm or ftot > 0)   # день учитывается в факте
    nb = NORM_BBF if is_norm else 0; no = NORM_OTHER if is_norm else 0; nt = NORM_TOTAL if is_norm else 0
    bf_short = max(0, nb - fb) if (is_elapsed and is_norm) else 0      # суточный недобор (справочно)
    oth_short = max(0, no - fo) if (is_elapsed and is_norm) else 0
    tot_short = max(0, nt - ftot) if (is_elapsed and is_norm) else 0
    if is_elapsed:
        if is_norm: elapsed += 1             # счётчик прошедших РАБОЧИХ дней (для плана)
        sum_bf += fb; sum_of += fo           # факт суммируем за все дни (вкл. выходные)
        cum_net = max(0, NORM_TOTAL * elapsed - (sum_bf + sum_of))   # накопл. недобор = чистый (план−факт)
    a = ws.cell(r, 1, ru(d)); a.border = bd; a.alignment = Alignment(horizontal="center")
    dn = ws.cell(r, 2, DOW[d.weekday()]); dn.border = bd; dn.alignment = Alignment(horizontal="center")
    vals = [fb if is_elapsed else None, (round(nb) if is_norm else "—"), bf_short if (is_elapsed and is_norm) else ("—" if not is_norm else 0),
            fo if is_elapsed else None, (round(no) if is_norm else "—"), oth_short if (is_elapsed and is_norm) else ("—" if not is_norm else 0),
            ftot if is_elapsed else None, (round(nt) if is_norm else "—"), tot_short if (is_elapsed and is_norm) else ("—" if not is_norm else 0),
            round(cum_net) if is_elapsed else None]
    for j, v in enumerate(vals, 3):
        cc = ws.cell(r, j, v if v is not None else "—"); cc.border = bd
        cc.alignment = Alignment(horizontal="right")
        if v is not None: cc.number_format = RUB
        cc.font = Font(size=10)
        if j in (5, 8, 11, 12) and isinstance(v, (int, float)) and v > 0:
            cc.font = Font(size=10, bold=True, color=RED)
    if not is_elapsed:                       # будущие дни — приглушить
        for j in range(1, ncols + 1): ws.cell(r, j).font = Font(size=10, color="9CA3AF")
        ws.cell(r, 4).number_format = RUB; ws.cell(r, 7).number_format = RUB; ws.cell(r, 10).number_format = RUB
    elif (r - hr) % 2 == 0:
        for j in range(1, ncols + 1):
            if ws.cell(r, j).fill.fgColor.rgb in (None, "00000000"): ws.cell(r, j).fill = PatternFill("solid", fgColor=G_LITE)
    r += 1

# Итог по прошедшим дням
tr = r
plan_bf_todate = round(NORM_BBF * elapsed); plan_oth_todate = round(NORM_OTHER * elapsed); plan_tot_todate = round(NORM_TOTAL * elapsed)
ws.cell(tr, 1, f"ИТОГО на {ru(datetime.date(*map(int, last_data.split('-'))))}").font = Font(bold=True, color="FFFFFF")
ws.merge_cells(start_row=tr, start_column=1, end_row=tr, end_column=2)
bf_short_net = max(0, plan_bf_todate - sum_bf)
oth_short_net = max(0, plan_oth_todate - sum_of)
tot_short_net = max(0, plan_tot_todate - (sum_bf + sum_of))
row_vals = [sum_bf, plan_bf_todate, bf_short_net, sum_of, plan_oth_todate, oth_short_net,
            sum_bf + sum_of, plan_tot_todate, tot_short_net, tot_short_net]
for j, v in enumerate(row_vals, 3):
    cc = ws.cell(tr, j, round(v)); cc.number_format = RUB; cc.alignment = Alignment(horizontal="right")
    cc.font = Font(bold=True, color="FFFFFF")
for j in range(1, ncols + 1):
    ws.cell(tr, j).fill = PatternFill("solid", fgColor=G_HEAD); ws.cell(tr, j).border = bd
ws.row_dimensions[tr].height = 22

# Блок-резюме
sr = tr + 2
day_bf = bbf.get(REPORT_DATE, 0); day_of = oth.get(REPORT_DATE, 0)
def kg(v): return f"{round(v):,} кг".replace(",", " ")
summary = [
    (f"За {_dstr}: ББФ заехало", kg(day_bf)),
    (f"За {_dstr}: прочие заехало", kg(day_of)),
    (f"За {_dstr}: всего заехало", kg(day_bf + day_of)),
    (" ", " "),
    ("Прошло рабочих дней", f"{elapsed} из {NWORK}"),
    ("ББФ: план на сегодня", f"{plan_bf_todate:,} кг".replace(",", " ")),
    ("ББФ: заехало", f"{round(sum_bf):,} кг".replace(",", " ")),
    ("ББФ: недобор", f"{round(plan_bf_todate - sum_bf):,} кг".replace(",", " ")),
    ("Всего: план на сегодня", f"{plan_tot_todate:,} кг".replace(",", " ")),
    ("Всего: заехало", f"{round(sum_bf + sum_of):,} кг".replace(",", " ")),
    ("Всего: недобор", f"{round(plan_tot_todate - (sum_bf + sum_of)):,} кг".replace(",", " ")),
    ("Прочее: заехало", f"{round(sum_of):,} кг".replace(",", " ")),
]
for i, (k, v) in enumerate(summary):
    a = ws.cell(sr + i, 1, k); a.font = Font(bold=("недобор" in k), color=RED if "недобор" in k else G_DARK, size=11)
    ws.merge_cells(start_row=sr + i, start_column=1, end_row=sr + i, end_column=2)
    b = ws.cell(sr + i, 3, v); b.font = Font(bold=True, color=RED if "недобор" in k else "111827", size=11)
    b.alignment = Alignment(horizontal="left")

for col, wd in zip("ABCDEFGHIJKL", [13, 6, 12, 12, 13, 12, 12, 13, 12, 12, 13, 14]): ws.column_dimensions[col].width = wd
ws.freeze_panes = "A5"
wb.save(OUT)

# копия в папку «Ежедневные отчёты за <месяц>» на рабочем столе (как остальные дневные)
import shutil
MNOM = ["", "январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]
DAILY_DIR = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[MONTH]}")
os.makedirs(DAILY_DIR, exist_ok=True)
shutil.copy2(OUT, os.path.join(DAILY_DIR, os.path.basename(OUT)))

# дата файла = дате цикла «на утро» (день данных +1)
_cd = __import__("datetime").date(int(REPORT_DATE[:4]),int(REPORT_DATE[5:7]),int(REPORT_DATE[8:10]))+__import__("datetime").timedelta(days=1)
_cyc_ts = __import__("time").mktime((_cd.year,_cd.month,_cd.day,12,0,0,0,0,-1))
os.utime(os.path.join(DAILY_DIR, os.path.basename(OUT)), (_cyc_ts,_cyc_ts))
print("OK:", os.path.basename(OUT), "| копия ->", DAILY_DIR)
print(f"рабочих дней {NWORK}, прошло {elapsed}; ББФ заехало {round(sum_bf):,} недобор {round(plan_bf_todate-sum_bf):,}; всего заехало {round(sum_bf+sum_of):,} недобор {round(plan_tot_todate-(sum_bf+sum_of)):,}".replace(",", " "))
if future: print("будущие даты (не в факт):", future)
