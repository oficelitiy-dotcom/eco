#!/usr/bin/env python3
"""Сверка «Кому мы должны — перевозчики»:
сопоставляет ОСВ счёт 60 (кредит конец = бухгалтерский долг) с операционным файлом
«Долги по перевозкам» (рейсы + ставка). За основу — перевозчик и сумма.
3 блока: (A) есть в ОСВ — сверка с рейсами; (B) ОСВ без рейсов; (C) рейсы без ОСВ (не проведены/оплачены)."""
import openpyxl, os, re, datetime
from collections import defaultdict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as XLImage
home = os.path.expanduser("~")
OSV = home + "/Downloads/Оборотно-сальдовая ведомость по счету 60 за 14.07.2026 - ... ООО  ЭКОГРАД.xlsx"
TRP = home + "/Downloads/Долги по перевозкам.xlsx"
TODAY = "2026-07-15"
OUT = home + f"/Downloads/Кому мы должны перевозки — {TODAY[8:]}.{TODAY[5:7]}.{TODAY[:4]}.xlsx"

# Оплаты перевозчикам по выписке (уменьшают долг). (перевозчик, сумма, дата, основание)
# Оплаты перевозчикам по выписке (по указанию — вычитаем из непроведённых рейсов; часть уже в 1С-сальдо ОСВ 14.07)
PAY = [
    ("ИП Макаренко Олег Александрович", 28000, "26.06", "счёт N37/26 транспортные услуги"),
    ("ИП Царьков Валерий Григорьевич", 40000, "26.06", "счёт N2 транспортные услуги"),
    ("Юрков Геннадий Юрьевич", 50000, "26.06", "услуга перевозок (самозанятый)"),
    ("ИП Симонова Наталья Святославна", 15000, "01.07", "транспортные услуги сч.20/21"),
    ("ИП Кирюхин Леонид Иванович", 21000, "01.07", "транспортные услуги сч.208"),
    ("ИП Сосновский Игорь Анатольевич", 44000, "01.07", "транспортные услуги УПД 17"),
    ("ТООИ Догма-Благо", 30000, "01.07", "транспортные услуги сч.267"),
    ("ООО ПРАЙМ ВЭЙС", 43000, "02.07", "транспортные услуги сч.513"),
    ("ООО САЙМОН-М", 35000, "02.07", "транспортные услуги сч.Т1СМ0000183"),
    ("ИП Счастливцев Сергей Евгеньевич", 22000, "02.07", "транспортные услуги сч.84"),
    ("Юрков Геннадий Юрьевич", 60000, "06.07", "услуга перевозок (самозанятый)"),
    ("ИП Клепов Николай Викторович", 24000, "06.07", "транспортные услуги сч.29"),
    ("ООО Орловская транспортная компания", 22000, "06.07", "транспортные услуги сч.195"),
    ("ООО АВТОСФЕРА", 20000, "06.07", "транспортные услуги сч.6058"),
    ("ИП Бейчун Константин Юриевич", 20000, "06.07", "транспортные услуги сч.53"),
    ("ИП Логвинов Михаил Александрович", 60000, "06.07", "транспортные услуги сч.54/56/58 (3×20 000)"),
    ("ИП Симонова Наталья Святославна", 14000, "06.07", "транспортные услуги сч.29"),
    ("ИП Мармулев Юрий Владимирович", 32000, "09.07", "транспортные услуги сч.19 от 31.05"),
    ("Юрков Геннадий Юрьевич", 30000, "09.07", "услуга перевозок (самозанятый)"),
    ("ООО СТРОЙПРОМРЕСУРС", 22000, "09.07", "транспортные услуги сч.112 от 12.05"),
    ("ИП Балан Роман Николаевич", 20000, "09.07", "транспортные услуги сч.57 от 02.06"),
    ("ИП Зеленченков Сергей Григорьевич", 43000, "13.07", "транспортные услуги сч.404 от 03.06"),
    ("ИП Симонова Наталья Святославна", 50000, "13.07", "транспортные услуги сч.22/23 (38 000 + 12 000)"),
    ("ИП Зайцев Василий Николаевич", 28000, "13.07", "транспортные услуги сч.14 от 16.06"),
    ("ООО АВТОСФЕРА", 20000, "13.07", "транспортные услуги сч.6062 от 14.05"),
    ("ИП Воробьева Наталья Александровна", 20000, "13.07", "транспортные услуги сч.274 от 23.05"),
    ("ООО ДОРТРАНС", 18300, "13.07", "транспортные услуги сч.296 от 06.05"),
    ("ИП Фомченков Владимир Валерьевич", 18000, "13.07", "транспортные услуги сч.137 от 08.06"),
]
PAY_TOTAL = round(sum(p[1] for p in PAY))
# оплаты перевозчикам ТОЛЬКО ЗА ДЕНЬ отчёта (день = TODAY − 1)
_dp = datetime.date(int(TODAY[:4]),int(TODAY[5:7]),int(TODAY[8:10])) - datetime.timedelta(days=1)
while _dp.weekday() >= 5: _dp -= datetime.timedelta(days=1)   # утро понедельника → пятница (пропуск сб/вс)
PAY_DAY_DDMM = f"{_dp.day:02d}.{_dp.month:02d}"
PAY_DAY_TOTAL = round(sum(p[1] for p in PAY if p[2]==PAY_DAY_DDMM))
_pay_dates = sorted({p[2] for p in PAY}, key=lambda d: d[3:5] + d[0:2])   # ДД.ММ -> сорт по ММ,ДД
PAY_PERIOD = _pay_dates[0] + "–" + _pay_dates[-1] if _pay_dates else ""

# --- ОСВ: контрагент -> кредит конец (кому мы должны по счёту 60) ---
ws = openpyxl.load_workbook(OSV, data_only=True)["Лист_1"]
osv = {}
skip = {"60", "60.01", "60.02"}
for r in ws.iter_rows(values_only=True):
    name = r[0]
    if not isinstance(name, str) or not name.strip(): continue
    n = name.strip(); low = n.lower()
    if low in skip or n in ("Счет", "Контрагенты", "Договоры"): continue
    if any(k in low for k in ("оборотно", "экоград", "выводимые", "единица", "ответствен", "должность")): continue
    if low.startswith(("договор", "без договор", "№", "б-", "б/", "основной", "дог ")) or re.match(r"^\d", n): continue   # договорные под-строки
    if "носов" in low: continue   # Носов А.В. — это тент (услуги), не перевозчик
    # ОСВ 14.07 = полный сч.60; исключаем материальных поставщиков и услуги (не перевозчики)
    if any(k in low for k in ("агроторг","обк","глобалтрейд","глобал трейд","рециклинг","промторгэкспорт",
            "кондипак","орелпласт","бондарев","экосервис","вымпелком","профтехинструмент","офисмаг",
            "сдэк","арно-плюс","юнифенс","сбл-партнер","логистика и склад","ампер-авто","кристалл","максиком")): continue
    ce = r[6]
    if isinstance(ce, (int, float)) and ce: osv[n] = ce

# --- рейсы: имя из файла -> сумма ставок ---
ws = openpyxl.load_workbook(TRP, data_only=True)["Лист1"]
raw = defaultdict(lambda: {"sum": 0, "cnt": 0, "np": 0})
triplist = []   # реестр рейсов: каждый рейс = строка
def diso(v): return v.date().isoformat() if hasattr(v, "date") else (v.isoformat() if hasattr(v, "isoformat") else None)
for r in list(ws.iter_rows(values_only=True))[1:]:
    p = r[9]; s = r[11]
    if not isinstance(p, str) or not p.strip(): continue
    p = p.strip()
    route = " → ".join(str(x).strip() for x in (r[3], r[4], r[5]) if isinstance(x, str) and x.strip())
    rec = {"load": diso(r[0]), "unload": diso(r[2]), "route": route, "name": p,
           "stavka": (s if isinstance(s, (int, float)) and s else None), "nds": r[12]}
    triplist.append(rec)
    if rec["stavka"]: raw[p]["sum"] += s; raw[p]["cnt"] += 1
    else: raw[p]["np"] += 1

# --- курируемое сопоставление: имя в рейсах -> контрагент ОСВ (None = нет в ОСВ) ---
MAP = {
 "Транссервис": "ТРАНССЕРВИС ООО", "Симонова": "Симонова Наталья Святославна",
 "Симнова": "Симонова Наталья Святославна", "Демьянченко н.П.": "Демьянченко Николай Петрович",
 "Григорьев": "Григорьев Дмитрий Александрович", "Григорьев Д.А": "Григорьев Дмитрий Александрович",
 "Подымако Д.": "Садымако Дмитрий Петрович ИП", "Подымако Д.П": "Садымако Дмитрий Петрович ИП",
 "Дортарнс": "ДОРТРАНС ООО", "Невров н В": "Невров Николай Васильевич",
 "Торговицкий Михаил Анатольевич": "Торговицкий Михаил Анатольевич", "Экосервис": "ГРУППА КОМПАНИЙ ЭКОСЕРВИС ООО",
 "Юрков": "Юрков Геннадий Юрьевич", "Альянск-Упак": "АЛЬЯНС - УПАК ООО",
 "Стройпромресурс": "СТРОЙПРОМРЕСУРС ООО", "Лазутко": "Лазутко Сергей Михайлович",
 "Гелашвили Г": "Гелашвили Гиа Отарович", "Гелашвили Гиа": "Гелашвили Гиа Отарович",
 "Гелашвили": "Гелашвили Гиа Отарович", "Макаренко": "Макаренко Олег Александрович",
 "Автосфера": "АВТОСФЕРА ООО", "Сидоренков ДА": "Сидоренков Дмитрий Алексеевич",
 "Орловская транспортная компания": "ОРЛОВСКАЯ ТРАНСПОРТНАЯ КОМПАНИЯ ООО", "Кулев ВБ": "Кулев Василий Борисович",
 "Логвинов М.": "Логвинов Михаил Александрович", "Логвинов М": "Логвинов Михаил Александрович",
 "Аксютин Д": "Аксютин Дмитрий Александрович", "«РБР-ТРАНС»": "РБР-ТРАНС ООО",
 "ООО «САЙМОН-М»": "САЙМОН-М ООО", "Орелпласт": "ОРЕЛПЛАСТ ООО",
 "Воробьева": "Воробьева Наталья Александровна", "Кирюхин": "Кирюхин Леонид Иванович",
 "Прайм Вэйс": "ПРАЙМ ВЭЙС ООО", "Клепов Н.В.": "Клепов Николай Викторович ИП",
 "Трофимов В.А.": "Трофимов Владимир Анатольевич", "Бейчун К. Ю.": "Бейчун Константин Юриевич ИП",
 "Кирюхин А.Н.": "Кирюхин Андрей Николаевич", "Пупов": "Пупов Андрей Александрович",
 "Кузин": "Кузин Сергей Николаевич", "ИП Кузин С.Н.": "Кузин Сергей Николаевич",
 "ГРУЗОПЕРЕВОЗКИ": "ГРУЗОПЕРЕВОЗКИ ООО", "Мармулев Ю.В.": "Мармулев Юрий Владимирович",
 "Балан Р.Н.": "Балан Роман Николаевич", "Счастливцев С.Е": "Счастливцев Сергей Евгеньевич",
 "Догма-Благо": "ДОГМА - БЛАГО ТООИ",
 # нет в ОСВ (не проведены / оплачены):
 "Демьянчиков Н.П": None, "Догма-Благо ": None, "ГлобалТрейд": None, "Вектор": None,
 "Зеленченков": None, "Петаев": None, "Венгерт": None, "Экобрянск": None, "Амеличев А.Е.": None,
 "Фомченков": None, "Зайцев": None, "Зайцев В.Н.": None, "ИП Сметанников А.Ю.": None,
 "Кривенцов А.В.": None, "ООО «ТЛК Р-ТРАНС»": None, "Фролов А.С.": None, "Ткаченко": None,
 "Альфа Транс": None, "ИП Иванюк Д.А.": None, "ООО Ампер-Авто": None,
 "ИП Бойдарико": None, "Савоничев": None, "ИП Сосновск": None,
 "ИП Сосновский": None, "ООО Лига Транс": None, "ИП Шинкарев В.А.": None,
 "ИП Григорьев Д.А.": "Григорьев Дмитрий Александрович",
 "ИП Амеличев А.Е.": None, "ИП Бойдарико В.Е.": None, "ИП Жилин С.С.": None,
 "ИП Кошечкин В.Н.": None, "ИП Паренко С.Г.": None, "ООО «ЮНИКОРН-ТК»,": None,
 "ООО Кондипак СМ": None, "ООО Новоком": None,
 "ИП Карханина С.В.": None, "ИП Шишкарев Д.А.": None, "ИП Башкатов Н.С.": None, "ИП Фомин И.А.": None,
 "ООО Дортранс": "ДОРТРАНС ООО",
 "ИП Тормышев": None, "ИП Афонин": None, "ИП Мосина Е.": None,
 "ИП Лазутко С.": "Лазутко Сергей Михайлович", "ИП Козлов С.": None, "ИП Бычинский": None, "ИП Пимаков": None,
 "ИП Повалей А.Л.": None,
 "ИП Самсонов": None, "ИП Зеленченков": None, "ИП Суслин Е.": None,
 "ИП Тутевич С.": None, "ИП Рашутин": None, "Автохран": None,
 "ИП Алексеенко": None, "ИП Тимошенко": None, "ИП Выборнов В.М.": None, "ИП Зикрань С.П.": None, "ИП Нечепай В.": None,
}
# заметки по неоднозначным
NOTE = {"Демьянчиков Н.П": "возможно тот же Демьянченко (опечатка), но в ОСВ нет",
        "ООО «ТЛК Р-ТРАНС»": "не путать с РБР-ТРАНС"}

# агрегируем рейсы по контрагенту ОСВ
trip_by_osv = defaultdict(lambda: {"sum": 0, "cnt": 0, "np": 0, "names": set()})
no_osv = []  # (имя, сумма, cnt, np)
unmapped = []
for nm, info in raw.items():
    if nm not in MAP:
        unmapped.append(nm); continue
    tgt = MAP[nm]
    if tgt is None:
        no_osv.append((nm, info["sum"], info["cnt"], info["np"]))
    else:
        g = trip_by_osv[tgt]
        g["sum"] += info["sum"]; g["cnt"] += info["cnt"]; g["np"] += info["np"]; g["names"].add(nm)
if unmapped:
    print("⚠️ НЕ СОПОСТАВЛЕНО (нет в MAP):", unmapped)

# === статус документов по каждому рейсу (расчётный признак) ===
# Долг попадает в ОСВ сч.60 только когда получены акт + договор-заявка перевозчика.
# Для каждого контрагента распределяем сумму из ОСВ по рейсам ОТ СТАРЫХ К НОВЫМ:
# покрытые суммой ОСВ → «документы получены (в 1С)»; свежий «хвост» сверх ОСВ → «не получены».
for t in triplist: t["canon"] = MAP.get(t["name"], "∅")
by_canon = defaultdict(list)
for idx, t in enumerate(triplist):
    by_canon[t["canon"]].append(idx)
for canon, idxs in by_canon.items():
    booked = osv.get(canon, 0) if canon not in (None, "∅") else 0
    # сортировка рейсов по дате погрузки (None в конец)
    idxs.sort(key=lambda i: triplist[i]["load"] or "9999")
    acc = 0.0
    for i in idxs:
        t = triplist[i]; s = t["stavka"]
        if not s:
            t["docs"] = "без ставки"; continue
        if acc + s <= booked + 0.5:
            t["docs"] = "получены"; acc += s
        elif acc < booked - 0.5:           # рейс попадает на границу — частично проведён
            t["docs"] = "получены"; acc += s
        else:
            t["docs"] = "не получены"
    if canon in (None, "∅"):               # совсем нет в ОСВ
        for i in idxs:
            if triplist[i]["stavka"]: triplist[i]["docs"] = "не получены"

# Итоги по статусу проведения (не получены = НЕ оплачено, долг есть, но не в 1С)
NOTBOOKED = round(sum(t["stavka"] for t in triplist if t.get("docs") == "не получены" and t["stavka"]))
OSV_TOTAL = round(sum(osv.values()))
GRAND = OSV_TOTAL   # долг перевозчикам = ОСВ сч.60 (1С, проведённое = уже нетто оплат). Непроведённые рейсы пересекаются с ОСВ (те же перевозчики) → в итог НЕ включаем, показываем справочно

# === workbook (стиль ЭКОГРАД) ===
thin = Side(style="thin", color="D1FAE5"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
RUB = '#,##0" ₽"'; DIFF = '+#,##0" ₽";-#,##0" ₽";"—"'
G_DARK="14532D"; G_HEAD="166534"; G_ALT="F0FDF4"; G_HL="DCFCE7"; G_TXT="14532D"
LOGO = "price-analytics/logo/ecograd-full.png"
MONTHS=["","января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"]
def date_ru(iso): y,m,d=iso.split("-"); return f"{int(d)} {MONTHS[int(m)]} {y} г."
out = openpyxl.Workbook(); w = out.active; w.title = "Сверка перевозчиков"
NC = 6
def banner(ws,title,ncols,extra=""):
    lastc=chr(ord("A")+ncols-1)
    ws.merge_cells(f"A1:{chr(ord('A')+ncols-2)}1")
    cd=ws.cell(1,ncols); cd.value="на "+date_ru(TODAY); cd.font=Font(bold=True,size=13,color=G_DARK)
    cd.alignment=Alignment(horizontal="right",vertical="center"); cd.fill=PatternFill("solid",fgColor="FFFFFF")
    c=ws["A1"]; c.value=title; c.font=Font(bold=True,size=16,color=G_DARK)
    c.alignment=Alignment(horizontal="center",vertical="center"); c.fill=PatternFill("solid",fgColor="FFFFFF")
    ws.row_dimensions[1].height=54
    for jj in range(1,ncols+1): ws.cell(1,jj).border=Border(bottom=Side(style="thick",color=G_HEAD))
    try:
        img=XLImage(LOGO); img.height=46; img.width=44; ws.add_image(img,"A1")
    except Exception: pass
    ws.merge_cells(f"A2:{lastc}2")
    c2=ws["A2"]; c2.value="ООО «ЭКОГРАД» · ИНН 3257071351 · г. Брянск"+(" · "+extra if extra else "")
    c2.font=Font(italic=True,size=9.5,color="6B7280"); c2.alignment=Alignment(horizontal="center")
    ws.row_dimensions[2].height=18; ws.sheet_view.showGridLines=False
banner(w,"КОМУ МЫ ДОЛЖНЫ ПЕРЕВОЗКИ",NC,"ОСВ сч.60 ↔ рейсы")
COLS=["Перевозчик","Долг по ОСВ (сч.60)","Сумма по рейсам","Разница (рейсы−ОСВ)","Рейсов","Комментарий"]
LEFTS={1,6}
def headrow(rr,cols,color=G_HEAD):
    for j,c in enumerate(cols,1):
        cell=w.cell(rr,j,c); cell.font=Font(bold=True,color="FFFFFF",size=10.5)
        cell.fill=PatternFill("solid",fgColor=color); cell.border=bd
        cell.alignment=Alignment(horizontal="left" if j in LEFTS else "center",vertical="center",wrap_text=True)
    w.row_dimensions[rr].height=30
ALT=PatternFill("solid",fgColor=G_ALT); HLF=PatternFill("solid",fgColor=G_HL)
headrow(4,COLS)
r=5; i=0
# секция A — есть в ОСВ (сортировка по перевозчику)
secA=PatternFill("solid",fgColor=G_HEAD)
w.merge_cells(start_row=r,start_column=1,end_row=r,end_column=NC)
cs=w.cell(r,1,"A. ЕСТЬ В ОСВ — сверка с рейсами"); cs.font=Font(bold=True,color="FFFFFF",size=11)
for j in range(1,NC+1): w.cell(r,j).fill=secA; w.cell(r,j).border=bd
cs.alignment=Alignment(horizontal="left",vertical="center"); w.row_dimensions[r].height=22; r+=1
totA_osv=totA_trip=0; matched_osv=set()
for name in sorted(osv, key=lambda s: s.lower()):
    o=round(osv[name]); g=trip_by_osv.get(name)
    matched_osv.add(name)
    ts=round(g["sum"]) if g else 0
    cnt=g["cnt"] if g else 0; np=g["np"] if g else 0
    diff=ts-o
    totA_osv+=o; totA_trip+=ts
    cmt=""
    if not g: cmt="нет рейсов в файле"
    elif diff>0: cmt="по рейсам больше — часть рейсов не проведена в 1С (не оплачена)"
    elif diff<0: cmt="ОСВ больше — старый долг / этих рейсов нет в файле"
    else: cmt="сходится"
    if np: cmt=(cmt+"; " if cmt else "")+f"{np} рейс(ов) без ставки"
    vals=[name,o,ts if g else None,diff if g else None,cnt if cnt else "",cmt]
    for j,v in enumerate(vals,1):
        cell=w.cell(r,j,v); cell.border=bd
        if i%2: cell.fill=ALT
        if j==1: cell.font=Font(bold=True,color=G_TXT)
        elif j==2: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(bold=True,color=G_TXT); cell.fill=HLF if i%2==0 else HLF
        elif j==3: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(color=G_TXT)
        elif j==4:
            cell.number_format=DIFF; cell.alignment=Alignment(horizontal="right")
            cell.font=Font(bold=True,color=("B91C1C" if (g and diff<0) else "15803D" if (g and diff>0) else "6B7280"))
        elif j==5: cell.alignment=Alignment(horizontal="center"); cell.font=Font(color="6B7280")
        else: cell.font=Font(color="6B7280",size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
    w.row_dimensions[r].height=20; r+=1; i+=1
# итог A
for j,v in enumerate(["ИТОГО по ОСВ (А)",round(totA_osv),round(totA_trip),round(totA_trip-totA_osv),"",""],1):
    cell=w.cell(r,j,v); cell.fill=secA; cell.font=Font(bold=True,color="FFFFFF"); cell.border=bd
    if j in (2,3): cell.number_format=RUB; cell.alignment=Alignment(horizontal="right")
    if j==4: cell.number_format=DIFF; cell.alignment=Alignment(horizontal="right")
w.row_dimensions[r].height=22; r+=2; i=0

# секция C — рейсы без ОСВ
secC=PatternFill("solid",fgColor="92400E")
w.merge_cells(start_row=r,start_column=1,end_row=r,end_column=NC)
cs=w.cell(r,1,"C. ЕСТЬ В РЕЙСАХ, НЕТ В ОСВ — НЕ оплачены, долг есть (не проведено в 1С)")
cs.font=Font(bold=True,color="FFFFFF",size=11)
for j in range(1,NC+1): w.cell(r,j).fill=secC; w.cell(r,j).border=bd
cs.alignment=Alignment(horizontal="left",vertical="center"); w.row_dimensions[r].height=22; r+=1
totC=0
for nm,s,cnt,np in sorted(no_osv, key=lambda x: x[0].lower()):
    s=round(s); totC+=s
    cmt=NOTE.get(nm,"")
    if np: cmt=(cmt+"; " if cmt else "")+f"{np} рейс(ов) без ставки"
    vals=[nm,None,s if s else None,None,cnt if cnt else "",cmt]
    for j,v in enumerate(vals,1):
        cell=w.cell(r,j,v); cell.border=bd
        if i%2: cell.fill=ALT
        if j==1: cell.font=Font(bold=True,color="92400E")
        elif j==3: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(bold=True,color="92400E"); cell.fill=PatternFill("solid",fgColor="FEF9E7")
        elif j==5: cell.alignment=Alignment(horizontal="center"); cell.font=Font(color="6B7280")
        elif j==6: cell.font=Font(color="6B7280",size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
    w.row_dimensions[r].height=20; r+=1; i+=1
for j,v in enumerate(["ИТОГО вне ОСВ (C)",None,round(totC),None,"",""],1):
    cell=w.cell(r,j,v); cell.fill=secC; cell.font=Font(bold=True,color="FFFFFF"); cell.border=bd
    if j==3: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right")
w.row_dimensions[r].height=22; r+=2

# ИТОГО общий — три строки: проведено в 1С + не проведено (не оплачено) = всего долг
def total_row(label, value, color, size=11):
    global r
    w.merge_cells(start_row=r,start_column=1,end_row=r,end_column=4)
    cg=w.cell(r,1,label); cv=w.cell(r,5,value)
    w.merge_cells(start_row=r,start_column=5,end_row=r,end_column=6)
    for j in range(1,NC+1): w.cell(r,j).fill=PatternFill("solid",fgColor=color); w.cell(r,j).border=bd
    cg.font=Font(bold=True,color="FFFFFF",size=size); cg.alignment=Alignment(horizontal="left",vertical="center")
    cv.font=Font(bold=True,color="FFFFFF",size=size); cv.number_format=RUB; cv.alignment=Alignment(horizontal="right")
    w.row_dimensions[r].height=24; r+=1
total_row("ВСЕГО КОМУ МЫ ДОЛЖНЫ ПЕРЕВОЗЧИКАМ (ОСВ сч.60, 1С)", GRAND, G_DARK, size=13)
total_row("Справочно: свежие рейсы без актов (пересекаются с ОСВ — в итог НЕ включены)", NOTBOOKED, "92400E")
w.row_dimensions[r-1].height=30

for col,wd in zip("ABCDEF",[34,18,16,18,8,40]): w.column_dimensions[col].width=wd
w.freeze_panes="A5"

# ====== Лист 2 — Реестр рейсов (даты + статус документов) ======
def ru(iso): return iso[8:]+"."+iso[5:7]+"."+iso[:4] if iso else "—"
w2 = out.create_sheet("Реестр рейсов")
NC2 = 8
banner(w2,"РЕЕСТР РЕЙСОВ",NC2,"даты и статус документов")
C2=["Погрузка","Выгрузка","Маршрут","Перевозчик (файл)","Контрагент 1С","Ставка","НДС%","Документы"]
L2={3,4,5}
for j,c in enumerate(C2,1):
    cell=w2.cell(4,j,c); cell.font=Font(bold=True,color="FFFFFF",size=10.5)
    cell.fill=PatternFill("solid",fgColor=G_HEAD); cell.border=bd
    cell.alignment=Alignment(horizontal="left" if j in L2 else "center",vertical="center",wrap_text=True)
w2.row_dimensions[4].height=30
DOCCOL={"получены":"15803D","не получены":"B91C1C","без ставки":"6B7280"}
DOCTXT={"получены":"✓ получены","не получены":"✗ не получены","без ставки":"— без ставки"}
r=5; i=0; got=notgot=0
# сортировка по дате погрузки, затем перевозчик
for t in sorted(triplist,key=lambda x:(x["load"] or "9999",x["name"])):
    canon = t["canon"] if t["canon"] not in (None,"∅") else "— нет в ОСВ"
    docs = t.get("docs","—")
    s = t["stavka"]
    if docs=="получены" and s: got+=s
    if docs=="не получены" and s: notgot+=s
    vals=[ru(t["load"]),ru(t["unload"]),t["route"],t["name"],canon,s,t["nds"],DOCTXT.get(docs,docs)]
    for j,v in enumerate(vals,1):
        cell=w2.cell(r,j,v); cell.border=bd
        if i%2: cell.fill=ALT
        if j in (1,2): cell.alignment=Alignment(horizontal="center"); cell.font=Font(color="374151",size=9.5)
        elif j==3: cell.font=Font(color="374151",size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
        elif j==4: cell.font=Font(bold=True,color=G_TXT,size=9.5)
        elif j==5: cell.font=Font(color="6B7280",size=9)
        elif j==6: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(bold=True,color=G_TXT)
        elif j==7: cell.alignment=Alignment(horizontal="center"); cell.font=Font(color="6B7280",size=9)
        else:
            cell.alignment=Alignment(horizontal="left"); cell.font=Font(bold=True,color=DOCCOL.get(docs,"6B7280"),size=9.5)
            cell.fill=PatternFill("solid",fgColor={"получены":"DCFCE7","не получены":"FEE2E2","без ставки":"F3F4F6"}.get(docs,"FFFFFF"))
    w2.row_dimensions[r].height=22 if not t["route"] else 30; r+=1; i+=1
# итоги по статусу документов
for label,val,color in [("ИТОГО: документы получены — проведено в 1С",round(got),"15803D"),
                        ("ИТОГО: документы НЕ получены — НЕ оплачено, не проведено",round(notgot),"B91C1C")]:
    w2.merge_cells(start_row=r,start_column=1,end_row=r,end_column=5)
    cg=w2.cell(r,1,label); cv=w2.cell(r,6,val)
    w2.merge_cells(start_row=r,start_column=6,end_row=r,end_column=8)
    for j in range(1,NC2+1): w2.cell(r,j).fill=PatternFill("solid",fgColor=color); w2.cell(r,j).border=bd
    cg.font=Font(bold=True,color="FFFFFF",size=11); cg.alignment=Alignment(horizontal="left",vertical="center")
    cv.font=Font(bold=True,color="FFFFFF",size=11); cv.number_format=RUB; cv.alignment=Alignment(horizontal="right")
    w2.row_dimensions[r].height=24; r+=1
for col,wd in zip("ABCDEFGH",[11,11,30,26,30,14,7,18]): w2.column_dimensions[col].width=wd
w2.freeze_panes="A5"

out.save(OUT)

# === копия в папку «Ежедневные отчёты за <месяц>» на рабочем столе (дата в имени) ===
import shutil
_dd, _mm, _yy = TODAY[8:], TODAY[5:7], TODAY[:4]
MNOM=["","январь","февраль","март","апрель","май","июнь","июль","август","сентябрь","октябрь","ноябрь","декабрь"]
DAILY_DIR = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[int(_mm)]}")
os.makedirs(DAILY_DIR, exist_ok=True)
shutil.copy2(OUT, os.path.join(DAILY_DIR, f"Кому мы должны перевозки — {_dd}.{_mm}.{_yy}.xlsx"))

# дата файла = дате отчёта (для сортировки папки по дате)
_cyc_ts = __import__("time").mktime((int(TODAY[:4]),int(TODAY[5:7]),int(TODAY[8:10]),12,0,0,0,0,-1))
os.utime(os.path.join(DAILY_DIR, f"Кому мы должны перевозки — {_dd}.{_mm}.{_yy}.xlsx"), (_cyc_ts,_cyc_ts))
print("копия ->", DAILY_DIR)

# === выгрузка состояния (ledger) в JSON — основа для ежедневного/еженедельного наслоения ===
import json
STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "logistics-debt")
os.makedirs(STATE_DIR, exist_ok=True)
state = {
    "as_of": TODAY,
    "osv_credit_60": {k: round(v) for k, v in sorted(osv.items())},
    "osv_total": OSV_TOTAL,
    "not_booked_total": NOTBOOKED,
    "grand_total": GRAND,
    "trips": [{"load": t["load"], "unload": t["unload"], "route": t["route"],
               "name": t["name"], "canon": (None if t["canon"] in (None, "∅") else t["canon"]),
               "stavka": t["stavka"], "nds": t["nds"], "docs": t.get("docs")} for t in triplist],
}
with open(os.path.join(STATE_DIR, "state_latest.json"), "w", encoding="utf-8") as f:
    json.dump(state, f, ensure_ascii=False, indent=1)
print("state ->", os.path.join("data", "logistics-debt", "state_latest.json"))

print("OK:",os.path.basename(OUT))
print("ОСВ всего:",round(sum(osv.values())),"| рейсы всего:",round(sum(v["sum"] for v in raw.values())))
print("В ОСВ есть рейсы:",len(trip_by_osv),"| ОСВ без рейсов:",len(osv)-len([n for n in osv if n in trip_by_osv]))
print("Рейсы без ОСВ:",len(no_osv),"на",round(totC))
