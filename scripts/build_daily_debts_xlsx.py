#!/usr/bin/env python3
"""Ежедневный отчёт по долгам (уточнённые).
Источник: файл «Долги уточненные <день>.xlsx» (юзер присылает каждый день).
  столбцы: Поставщик | Сумма долга | Сумма аванса | Комментарий | На оплату
Берётся самый свежий такой файл из ~/Downloads. Дата отчёта: день из имени, месяц/год — по дате файла.
Выход: ~/Downloads/Ежедневный отчёт по долгам — ДД.ММ.ГГГГ.xlsx (+ копия в папку месяца на рабочем столе).
"""
import openpyxl, os, re, glob, datetime, json
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as XLImage

home = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.abspath(__file__))
DL = home + "/Downloads"
DATA_DIR = os.path.join(ROOT, "..", "data", "city-collection-debt")

# --- найти самый свежий входной файл: «Долги уточненные NN.xlsx», «Долги NN.xlsx» или «менгор*.xlsx» ---
INPAT = re.compile(r"^(Долги (уточн\w*\s*)?\d+|менгор\w*)\.xlsx$", re.I)
cands = [f for f in glob.glob(os.path.join(DL, "Долги*.xlsx")) + glob.glob(os.path.join(DL, "менгор*.xlsx"))
         if "~$" not in f and INPAT.match(os.path.basename(f))]
if not cands:
    raise SystemExit("Не найден входной файл «Долги уточненные NN.xlsx» / «Долги NN.xlsx» / «менгор.xlsx» в ~/Downloads")
SRC = max(cands, key=os.path.getmtime)
# опц. 2-й аргумент: явное имя файла-источника (подстрока), напр. "Долги уточненные за 24"
import sys as _s
if len(_s.argv) > 2 and _s.argv[2].strip():
    _m = [f for f in glob.glob(os.path.join(DL, "*.xlsx")) if _s.argv[2].strip().lower() in os.path.basename(f).lower() and "~$" not in f]
    if _m: SRC = max(_m, key=os.path.getmtime)
mt = datetime.datetime.fromtimestamp(os.path.getmtime(SRC))
mday = re.search(r"(\d{1,2})", os.path.basename(SRC))
day = int(mday.group(1)) if mday else mt.day
AS_OF = f"{mt.year:04d}-{mt.month:02d}-{day:02d}"
# опциональный аргумент: дата отчёта вручную (YYYY-MM-DD или DD) —
# напр. файл «Долги 22» = состояние на утро 23: python3 build_daily_debts_xlsx.py 2026-06-23
import sys as _sys
if len(_sys.argv) > 1 and _sys.argv[1].strip():
    a = _sys.argv[1].strip()
    AS_OF = a if re.match(r"\d{4}-\d{2}-\d{2}$", a) else f"{mt.year:04d}-{mt.month:02d}-{int(a):02d}"
_d, _m, _y = AS_OF[8:], AS_OF[5:7], AS_OF[:4]
OUT = os.path.join(DL, f"Долги менеджера городского сбора — {_d}.{_m}.{_y}.xlsx")

# --- ручные коррекции долга (подстрока имени -> новый долг) ---
CORRECT = {}   # ручные коррекции (пусто; источник актуален)

# --- читаем источник ---
ws = openpyxl.load_workbook(SRC, data_only=True).active
def num(v):
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, str):
        s = v.replace(" ", "").replace("\xa0", "").replace(",", ".")
        try: return float(s)
        except ValueError: return None
    return None
rows = []
seen_header = False
for r in ws.iter_rows(values_only=True):
    vals = list(r) + [None] * 8
    # ищем заголовок и колонки по подписи «Поставщик»
    if not seen_header:
        if any(isinstance(x, str) and x.strip() == "Поставщик" for x in vals):
            seen_header = True
        continue
    name = vals[3]
    if not isinstance(name, str) or not name.strip():
        continue
    rows.append({"name": name.strip(), "debt": num(vals[4]) or 0.0,
                 "adv": num(vals[5]) or 0.0, "cmt": (str(vals[6]).strip() if vals[6] else ""),
                 "topay": num(vals[7]) or 0.0})
# применяем ручные коррекции долга
for x in rows:
    for key, val in CORRECT.items():
        if key.lower() in x["name"].lower(): x["debt"] = float(val)

# --- предыдущий снимок (для разницы долга к пред. дню) ---
os.makedirs(DATA_DIR, exist_ok=True)
prev = {}
prev_date = None
snaps = sorted(glob.glob(os.path.join(DATA_DIR, "snap_*.json")))
for sp in snaps:
    sd = os.path.basename(sp)[5:15]
    if sd < AS_OF:                      # берём ближайший предыдущий по дате
        try:
            prev = {k: v for k, v in json.load(open(sp, encoding="utf-8"))["debt"].items()}
            prev_date = sd
        except Exception: pass
# разница долга к предыдущему дню (+ долг вырос, − долг уменьшился); None если нет базы/новый
for x in rows:
    if not prev:
        x["diff"] = None
    elif x["name"] in prev:
        x["diff"] = round(x["debt"] - prev[x["name"]])
    else:
        x["diff"] = round(x["debt"]) if x["debt"] else None   # новый контрагент
        x["new"] = x["debt"] > 0

with_debt = sorted([x for x in rows if x["debt"] > 0], key=lambda x: -x["debt"])
adv_only = sorted([x for x in rows if x["debt"] <= 0 and x["adv"] > 0], key=lambda x: -x["adv"])
info = [x for x in rows if x["debt"] <= 0 and x["adv"] <= 0]
TOT_DEBT = round(sum(x["debt"] for x in with_debt))
TOT_ADV = round(sum(x["adv"] for x in rows))
TOT_PAY = round(sum(x["topay"] for x in rows))
TOT_DIFF = round(sum((x["diff"] or 0) for x in rows)) if prev else None

# === стиль ЭКОГРАД ===
thin = Side(style="thin", color="D1FAE5"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
RUB = '#,##0" ₽"'
G_DARK="14532D"; G_HEAD="166534"; G_ALT="F0FDF4"; G_HL="DCFCE7"; G_TXT="14532D"
LOGO = os.path.join(ROOT, "..", "price-analytics", "logo", "ecograd-full.png")
MONTHS=["","января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"]
def date_ru(iso): y,m,d=iso.split("-"); return f"{int(d)} {MONTHS[int(m)]} {y} г."

out = openpyxl.Workbook(); w = out.active; w.title = "Долги (уточнённые)"
NC = 6
DIFFFMT = '+#,##0" ₽";-#,##0" ₽";"—"'
def banner(title, extra=""):
    lastc = chr(ord("A")+NC-1)
    w.merge_cells(f"A1:{chr(ord('A')+NC-2)}1")
    cd=w.cell(1,NC); cd.value="на "+date_ru(AS_OF); cd.font=Font(bold=True,size=12,color=G_DARK)
    cd.alignment=Alignment(horizontal="right",vertical="center"); cd.fill=PatternFill("solid",fgColor="FFFFFF")
    c=w["A1"]; c.value=title; c.font=Font(bold=True,size=15,color=G_DARK)
    c.alignment=Alignment(horizontal="center",vertical="center"); c.fill=PatternFill("solid",fgColor="FFFFFF")
    w.row_dimensions[1].height=54
    for jj in range(1,NC+1): w.cell(1,jj).border=Border(bottom=Side(style="thick",color=G_HEAD))
    try:
        img=XLImage(LOGO); img.height=46; img.width=44; w.add_image(img,"A1")
    except Exception: pass
    w.merge_cells(f"A2:{lastc}2")
    c2=w["A2"]; c2.value="ООО «ЭКОГРАД» · ИНН 3257071351 · г. Брянск"+(" · "+extra if extra else "")
    c2.font=Font(italic=True,size=9.5,color="6B7280"); c2.alignment=Alignment(horizontal="center")
    w.row_dimensions[2].height=18
    w.merge_cells(f"A3:{lastc}3")
    c3=w["A3"]; c3.value="Дата отчёта: "+date_ru(AS_OF); c3.font=Font(bold=True,size=11,color=G_HEAD)
    c3.alignment=Alignment(horizontal="center",vertical="center")
    for jj in range(1,NC+1): w.cell(3,jj).fill=PatternFill("solid",fgColor="ECFDF5")
    w.row_dimensions[3].height=20; w.sheet_view.showGridLines=False

banner("ДОЛГИ МЕНЕДЖЕРА ГОРОДСКОГО СБОРА", ("Δ к "+date_ru(prev_date)) if prev_date else "ввод остатков")
dcol = "Разница к " + (prev_date[8:]+"."+prev_date[5:7]) if prev_date else "Разница"
COLS=["Контрагент","Сумма долга",dcol,"Сумма аванса","На оплату","Комментарий"]
LEFTS={1,6}
for j,c in enumerate(COLS,1):
    cell=w.cell(4,j,c); cell.font=Font(bold=True,color="FFFFFF",size=10.5)
    cell.fill=PatternFill("solid",fgColor=G_HEAD); cell.border=bd
    cell.alignment=Alignment(horizontal="left" if j in LEFTS else "center",vertical="center",wrap_text=True)
w.row_dimensions[4].height=26
ALT=PatternFill("solid",fgColor=G_ALT); HLF=PatternFill("solid",fgColor=G_HL); secfill=PatternFill("solid",fgColor=G_HEAD)

def section(title):
    global r
    w.merge_cells(start_row=r,start_column=1,end_row=r,end_column=NC)
    cs=w.cell(r,1,title); cs.font=Font(bold=True,color="FFFFFF",size=11)
    for j in range(1,NC+1): w.cell(r,j).fill=secfill; w.cell(r,j).border=bd
    cs.alignment=Alignment(horizontal="left",vertical="center"); w.row_dimensions[r].height=22; r+=1

def datarow(x, i):
    global r
    diff = x.get("diff")
    vals=[x["name"], (round(x["debt"]) if x["debt"]>0 else None),
          diff,
          (round(x["adv"]) if x["adv"]>0 else None),
          (round(x["topay"]) if x["topay"]>0 else None), x["cmt"]]
    cash = "налич" in x["cmt"].lower()
    for j,v in enumerate(vals,1):
        cell=w.cell(r,j,v); cell.border=bd
        if i%2: cell.fill=ALT
        if j==1: cell.font=Font(bold=True,color=G_TXT,size=10)
        elif j==2: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(bold=True,color=G_TXT)
        elif j==3:
            cell.number_format=DIFFFMT; cell.alignment=Alignment(horizontal="right")
            # долг вырос → красный (мы должны больше), уменьшился → зелёный
            col = "B91C1C" if (diff and diff>0) else "15803D" if (diff and diff<0) else "9CA3AF"
            cell.font=Font(bold=bool(diff),color=col)
            if x.get("new"): cell.value=diff; cell.comment=None
        elif j==4: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(color="2563EB")
        elif j==5: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(bold=True,color="B45309")
        else:
            txt=x["cmt"]+("  · новый" if x.get("new") else "")
            cell.value=txt; cell.font=Font(color=("B45309" if cash else "6B7280"),size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
    if vals[1] is not None: w.cell(r,2).fill=HLF
    w.row_dimensions[r].height=20; r+=1

def total_line(label, debt, diff, adv, pay):
    global r
    vals=[label, debt, diff, adv, pay, ""]
    for j,v in enumerate(vals,1):
        cell=w.cell(r,j,v); cell.fill=secfill; cell.font=Font(bold=True,color="FFFFFF"); cell.border=bd
        if j==3 and v is not None: cell.number_format=DIFFFMT; cell.alignment=Alignment(horizontal="right")
        elif j in (2,4,5) and v is not None: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right")
    w.row_dimensions[r].height=22; r+=1

r=5
# одна общая таблица в алфавитном порядке
all_rows = sorted(rows, key=lambda y: y["name"].lower())
for i,x in enumerate(all_rows): datarow(x,i)

# ВСЕГО
cg=w.cell(r,1,"ВСЕГО ПО ОТЧЁТУ")
w.cell(r,2,TOT_DEBT); w.cell(r,3,TOT_DIFF); w.cell(r,4,TOT_ADV); w.cell(r,5,TOT_PAY if TOT_PAY else None); w.cell(r,6,"")
for j in range(1,NC+1):
    cell=w.cell(r,j); cell.fill=PatternFill("solid",fgColor=G_DARK); cell.border=bd
    cell.font=Font(bold=True,color="FFFFFF",size=12)
    if j==3 and cell.value is not None: cell.number_format=DIFFFMT; cell.alignment=Alignment(horizontal="right")
    elif j in (2,4,5) and cell.value is not None: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right")
cg.alignment=Alignment(horizontal="left",vertical="center")
w.row_dimensions[r].height=28

for col,wd in zip("ABCDEF",[40,16,16,16,14,34]): w.column_dimensions[col].width=wd
w.freeze_panes="A5"
out.save(OUT)

# --- сохранить снимок текущего дня (для разницы в следующие дни) ---
json.dump({"as_of": AS_OF, "debt": {x["name"]: round(x["debt"]) for x in rows},
           "adv": {x["name"]: round(x["adv"]) for x in rows if x["adv"]>0},
           "total_debt": TOT_DEBT, "total_adv": TOT_ADV},
          open(os.path.join(DATA_DIR, f"snap_{AS_OF}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# копия в папку «Ежедневные отчёты за <месяц>»
import shutil
MNOM=["","январь","февраль","март","апрель","май","июнь","июль","август","сентябрь","октябрь","ноябрь","декабрь"]
DAILY_DIR = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[int(_m)]}")
os.makedirs(DAILY_DIR, exist_ok=True)
shutil.copy2(OUT, os.path.join(DAILY_DIR, os.path.basename(OUT)))

# дата файла = дате отчёта (для сортировки папки по дате)
_cyc_ts = __import__("time").mktime((int(AS_OF[:4]),int(AS_OF[5:7]),int(AS_OF[8:10]),12,0,0,0,0,-1))
os.utime(os.path.join(DAILY_DIR, os.path.basename(OUT)), (_cyc_ts,_cyc_ts))

print("Источник:", os.path.basename(SRC))
print("OK:", os.path.basename(OUT), "| на", AS_OF)
print(f"Долг: {TOT_DEBT} ₽ ({len(with_debt)}) | Аванс: {TOT_ADV} ₽ | На оплату: {TOT_PAY} ₽ | инфо-строк: {len(info)}")
print("копия ->", DAILY_DIR)
