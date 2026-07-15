#!/usr/bin/env python3
"""Отчёт «Долги менеджера Транзит».
Ввод остатков (база) на 23.06.2026; далее наслоение по дням через снимки (разница к пред. дню).
Минус = аванс (мы должны / переплата). Стиль ЭКОГРАД. Копия в папку месяца.
Запуск: python3 scripts/build_transit_manager_xlsx.py [YYYY-MM-DD|DD]
"""
import os, re, json, glob, sys
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as XLImage
import openpyxl

home = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "..", "data", "transit-manager-debt")
AS_OF = "2026-06-23"
if len(sys.argv) > 1 and sys.argv[1].strip():
    a = sys.argv[1].strip()
    AS_OF = a if re.match(r"\d{4}-\d{2}-\d{2}$", a) else f"2026-06-{int(a):02d}"
_d, _m, _y = AS_OF[8:], AS_OF[5:7], AS_OF[:4]
OUT = home + f"/Downloads/Долги менеджера Транзит — {_d}.{_m}.{_y}.xlsx"

# --- ВВОД ОСТАТКОВ (контрагент, сумма [+долг / −аванс], комментарий) ---
ROWS = [
    ("Агроторг", 3773115, "оплата 01.07 1 000 000 + оплата 09.07 400 000 (дог.178826245, макулатура)"),
    ("Альбина", 37000, "внимание — май"),
    ("Альбина (июнь)", 73000, "внимание — июнь"),
    ("Анатолий Орёл", -8752, "аванс"),
    ("Брянконфи", 203240, "+закупка 26.06 121 980 (акт 2789)"),
    ("Владимир Людиново", 61, ""),
    ("Вторпроект Белгород", 10340, ""),
    ("Глобалтрейд", 1535818, "сверено с внутр. учётом: сальдо 1 635 818 − оплата 13.07 100 000 (банк, в учёте ещё нет) = 1 535 818"),
    ("Дина Орёл", 152250, "по указанию 152 250 (оплата/корректировка 69 978 за закупку 06.07)"),
    ("ИП Алексеев", 274, "«Валера»: оплата 03.07 225 500 картой Кристины + закупка 02.07 225 774"),
    ("ИП Голофаева", 211706, "сверено с внутр. учётом = 211 706 (закупки картон 08.06 197 604 + 13.07 20340×10,9 = 221 706 − оплаты 121 394 + 10 000). Раньше ошибочно −13 992: 13.07-закупка была записана на Технопарк"),
    ("Комоза", 213610, "аванс 5 + закупка 13.07 213 615 (18180×11,75, тюк → ББФ)"),
    ("Максим гофратара", 339060, "702 810 + закупка 13.07 136 250 (12500×10,90, тюк → ББФ) − оплата 13.07 налом 500 000"),
    ("МПК Коломинский", -168386, "аванс: оплата 06.07 350 000 − закупка 02.07 55 614 (FOTON 18538×3,00) − закупка 10.07 126 000 (18109+17891 ×3,50); все → Промсталь полигон"),
    ("Никита ангары", -12, "аванс"),
    ("Орион", 319377, "129 723 + закупка 13.07 289 654 (36665×7,90, полигон → Промсталь) − оплата 13.07 100 000"),
    ("Предо", 582011, "380 361 + закупка 14.07 201 650 (ДАФ О181Г 20165×10,00, тюк → ББФ)"),
    ("Сергей Тула", 106, "по указанию 106 (закупки 06.07 + оплаты закрыли в ноль)"),
    ("Артем Беларус", 6600, "внимание"),
    ("Рустара", 73500, "внимание"),
    ("Сергей Курск (ИП Исиев, ИП Иванов)", 0, "плёнка → Техинвест; оплата 09.07 123 597 (Исаев С.Ю., дог.03/03-26, сч.8) → 0"),
    ("Сергиево-Посадский МПК", -537949, "аванс 355 000 − закупки (приёмка×3,55): 01.07 65 746 + 09.07 130 406 + 10.07 66 289 + 14.07 64 610 = 327 051 − оплата 14.07 510 000 (дог.15972) → аванс 537 949"),
    ("Тандер", 0, ""),
    ("Тарас", 28, "48 + закупка 09.07 222 480 (20600×10,80) − оплата 10.07 222 500 (внутр. учёт; это банк-платёж 10.07, помеченный «Зелёный город») → ≈0"),
    ("Техинвест", 41900, "внимание"),
    ("Технопарк СМ", 712305, "сверено с внутр. учётом = 712 305 (цена 07.07 = 10,20, не 10,80). Закупка 13.07 20340×10,90 = 221 706 (МАН О518ММ) — по файлу НЕ Технопарка (др. лист, сальдо 211 706); уточнить поставщика"),
    ("Зелёный город", 0, "оплата 10.07 222 500 за макулатуру (дог.М10-04/2024) → расчёт закрыт; закупку/остаток уточнить"),
    ("Метро Кэш энд Керри", -10000, "оплаты 50 000 (13.07) + 10 000 (14.07) за макулатуру; закупку/остаток уточнить → аванс 10 000"),
    ("Можайский МПК", -162000, "оплата 14.07 162 000 (макулатура, лот 15863); поставки на доске нет → аванс, уточнить"),
    ("БПК", 0, "оплата 13.07 30 000 за макулатуру → расчёт закрыт; закупку/остаток уточнить"),
    ("Цессор", -73, "153 827 − оплата 14.07 налом 153 900 (обналичка с карты) → ≈0"),
    ("Чистая планета б/н", 834658, "по указанию 834 658 (+закупка 07.07 141 036, 20440×6,90 → ББФ)"),
    ("Чистая планета нал", 193370, "ИП Натаров (наличка); по указанию 193 370"),
]
rows = [{"name": n, "debt": (v if v > 0 else 0), "adv": (-v if v < 0 else 0), "cmt": c} for n, v, c in ROWS]

# --- предыдущий снимок (разница) ---
os.makedirs(DATA_DIR, exist_ok=True)
prev, prev_date = {}, None
for sp in sorted(glob.glob(os.path.join(DATA_DIR, "snap_*.json"))):
    sd = os.path.basename(sp)[5:15]
    if sd < AS_OF:
        try:
            prev = json.load(open(sp, encoding="utf-8"))["debt"]; prev_date = sd
        except Exception: pass
for x in rows:
    if not prev: x["diff"] = None
    elif x["name"] in prev: x["diff"] = round(x["debt"] - prev[x["name"]])
    else: x["diff"] = round(x["debt"]) if x["debt"] else None; x["new"] = x["debt"] > 0

TOT_DEBT = round(sum(x["debt"] for x in rows))
TOT_ADV = round(sum(x["adv"] for x in rows))
TOT_DIFF = round(sum((x["diff"] or 0) for x in rows)) if prev else None

# === стиль ЭКОГРАД ===
thin = Side(style="thin", color="D1FAE5"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
RUB = '#,##0" ₽"'; DIFFFMT = '+#,##0" ₽";-#,##0" ₽";"—"'
G_DARK="14532D"; G_HEAD="166534"; G_ALT="F0FDF4"; G_HL="DCFCE7"; G_TXT="14532D"
LOGO = os.path.join(ROOT, "..", "price-analytics", "logo", "ecograd-full.png")
MONTHS=["","января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"]
def date_ru(iso): y,m,dd=iso.split("-"); return f"{int(dd)} {MONTHS[int(m)]} {y} г."

out = openpyxl.Workbook(); w = out.active; w.title = "Транзит"
NC = 4   # колонку «Разница» скрыли (по запросу)
lastc = chr(ord("A")+NC-1)
w.merge_cells(f"A1:{chr(ord('A')+NC-2)}1")
cd=w.cell(1,NC); cd.value="на "+date_ru(AS_OF); cd.font=Font(bold=True,size=12,color=G_DARK)
cd.alignment=Alignment(horizontal="right",vertical="center"); cd.fill=PatternFill("solid",fgColor="FFFFFF")
c=w["A1"]; c.value="ДОЛГИ МЕНЕДЖЕРА ТРАНЗИТ"; c.font=Font(bold=True,size=15,color=G_DARK)
c.alignment=Alignment(horizontal="center",vertical="center"); c.fill=PatternFill("solid",fgColor="FFFFFF")
w.row_dimensions[1].height=54
for jj in range(1,NC+1): w.cell(1,jj).border=Border(bottom=Side(style="thick",color=G_HEAD))
try:
    img=XLImage(LOGO); img.height=46; img.width=44; w.add_image(img,"A1")
except Exception: pass
w.merge_cells(f"A2:{lastc}2")
c2=w["A2"]; c2.value="ООО «ЭКОГРАД» · ИНН 3257071351 · г. Брянск" + ("" if prev_date else " · ввод остатков")
c2.font=Font(italic=True,size=9.5,color="6B7280"); c2.alignment=Alignment(horizontal="center")
w.row_dimensions[2].height=18
w.merge_cells(f"A3:{lastc}3")
c3=w["A3"]; c3.value="Дата отчёта: "+date_ru(AS_OF); c3.font=Font(bold=True,size=11,color=G_HEAD)
c3.alignment=Alignment(horizontal="center",vertical="center")
for jj in range(1,NC+1): w.cell(3,jj).fill=PatternFill("solid",fgColor="ECFDF5")
w.row_dimensions[3].height=20; w.sheet_view.showGridLines=False

COLS=["Контрагент","Сумма долга","Сумма аванса","Комментарий"]   # без колонки «Разница»
LEFTS={1,4}
for j,cc in enumerate(COLS,1):
    cell=w.cell(4,j,cc); cell.font=Font(bold=True,color="FFFFFF",size=10.5)
    cell.fill=PatternFill("solid",fgColor=G_HEAD); cell.border=bd
    cell.alignment=Alignment(horizontal="left" if j in LEFTS else "center",vertical="center",wrap_text=True)
w.row_dimensions[4].height=26
ALT=PatternFill("solid",fgColor=G_ALT); HLF=PatternFill("solid",fgColor=G_HL)

r=5; i=0
for x in sorted(rows, key=lambda y: y["name"].lower()):
    vals=[x["name"], (round(x["debt"]) if x["debt"]>0 else (0 if x["adv"]==0 else None)),
          (round(x["adv"]) if x["adv"]>0 else None), x["cmt"]]
    for j,v in enumerate(vals,1):
        cell=w.cell(r,j,v); cell.border=bd
        if i%2: cell.fill=ALT
        if j==1: cell.font=Font(bold=True,color=G_TXT,size=10)
        elif j==2: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(bold=True,color=G_TXT)
        elif j==3: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(color="2563EB")
        else:
            cell.value=x["cmt"]+("  · новый" if x.get("new") else "")
            cell.font=Font(color="6B7280",size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
    if vals[1] not in (None,0): w.cell(r,2).fill=HLF
    w.row_dimensions[r].height=20; r+=1; i+=1

# ИТОГО (аванс вычитается из долга)
NET = TOT_DEBT - TOT_ADV
vals=["ВСЕГО (долг − аванс)", NET, TOT_ADV, ""]
for j,v in enumerate(vals,1):
    cell=w.cell(r,j,v); cell.fill=PatternFill("solid",fgColor=G_DARK); cell.border=bd; cell.font=Font(bold=True,color="FFFFFF",size=12)
    if j in (2,3) and v is not None: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right")
w.cell(r,1).alignment=Alignment(horizontal="left",vertical="center"); w.row_dimensions[r].height=28
for col,wd in zip("ABCD",[34,16,16,34]): w.column_dimensions[col].width=wd
w.freeze_panes="A5"
out.save(OUT)

# снимок + копия в папку месяца
json.dump({"as_of": AS_OF, "debt": {x["name"]: round(x["debt"]) for x in rows},
           "adv": {x["name"]: round(x["adv"]) for x in rows if x["adv"]>0},
           "total_debt": TOT_DEBT, "total_adv": TOT_ADV},
          open(os.path.join(DATA_DIR, f"snap_{AS_OF}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
import shutil
MNOM=["","январь","февраль","март","апрель","май","июнь","июль","август","сентябрь","октябрь","ноябрь","декабрь"]
DAILY=os.path.join(home,"Desktop",f"Ежедневные отчёты за {MNOM[int(_m)]}")
os.makedirs(DAILY,exist_ok=True); shutil.copy2(OUT, os.path.join(DAILY, os.path.basename(OUT)))

# дата файла = дате отчёта (для сортировки папки по дате)
_cyc_ts = __import__("time").mktime((int(AS_OF[:4]),int(AS_OF[5:7]),int(AS_OF[8:10]),12,0,0,0,0,-1))
os.utime(os.path.join(DAILY, os.path.basename(OUT)), (_cyc_ts,_cyc_ts))

print("OK:", os.path.basename(OUT), "| на", AS_OF)
print(f"Долг: {TOT_DEBT:,} ₽ | Аванс: {TOT_ADV:,} ₽ | контрагентов: {len(rows)}".replace(",", " "))
print("копия ->", DAILY)
