#!/usr/bin/env python3
"""Отчёт «Кому мы должны — офис: услуги и аренда».

Модель: ВВОД ОСТАТКОВ + наслоение движений по счетам (как у перевозок).
  • Остатки на дату фиксируются один раз из ОСВ сч.60 (файл «офис долг.xlsx»)
    в data/office-debt/opening_balance_<дата>.json.
  • Ежедневные/недельные данные по счетам кладутся в data/office-debt/ledger.json:
      {"date","contractor","kind":"оплата|начисление","amount","account","note"}
    оплата уменьшает долг, начисление — увеличивает (новый счёт/новый контрагент).
  • Текущий долг = остаток + начисления − оплаты. Отчёт собирается на актуальную дату.

Запуск: python3 scripts/build_office_debt_xlsx.py
"""
import openpyxl, os, re, json, shutil
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.drawing.image import Image as XLImage

home = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = home + "/Downloads/офис долг.xlsx"
OPEN_AS_OF = "2026-06-18"            # дата ввода остатков (ОСВ за 18.06.2026)
DATA_DIR = os.path.join(ROOT, "..", "data", "office-debt")
SRC_DIR = os.path.join(DATA_DIR, "sources")
OPEN_FILE = os.path.join(DATA_DIR, f"opening_balance_{OPEN_AS_OF}.json")
LEDGER_FILE = os.path.join(DATA_DIR, "ledger.json")  # оплаты/начисления (заполняю из выписок)
STATE_FILE = os.path.join(DATA_DIR, "state_latest.json")
OUT_DIR = home + "/Downloads"
OUT_BASE = "Долги по услугам и аренде"   # дата добавляется в имя файла ниже

CATS = ["Аренда", "Ремонт и обслуживание авто", "Ремонт оборудования", "ИТ и техподдержка",
        "Связь и интернет", "Канцтовары, вода и хозтовары", "Подбор персонала", "Прочие услуги и расчёты"]
# подстрока имени (UPPER) -> (категория, комментарий)
CMAP = {
    "ОШИБОЧНЫЙ ПЛАТ":       ("Аренда", "ошибочный платёж 1 500 000 ₽ · в долг 500 000"),
    "РАРС МЕДИА":           ("Аренда", "аренда нежилого помещения"),
    "РЕЦИКЛИНГ ПЛЮС":       ("Аренда", "аренда"),
    "КУЗЬМЕНКО":            ("Ремонт и обслуживание авто", "ремонт авто"),
    "ГУЛЕВИЧ":              ("Ремонт и обслуживание авто", "ремонт авто"),
    "КИВОЛЯ":               ("Ремонт и обслуживание авто", "шиномонтаж"),
    "НАТАРОВ":              ("Ремонт и обслуживание авто", "мойка"),
    "НОСОВ":                ("Ремонт и обслуживание авто", "тент"),
    "ФРОМЕШКИН":            ("Ремонт оборудования", "ремонт прессов"),
    "ЭКОПЛАСТ РЕСУРС":      ("Ремонт оборудования", "пресс"),
    "ИД МАШИНЕРИ":          ("Ремонт оборудования", "ремонт погрузчика Komatsu"),
    "БЕТОНЭКС":             ("Материалы и оборудование", "бетон"),
    "БЕЛЫШЕВ":              ("ИТ и техподдержка", "1С обслуживание"),
    "ЯРОСЛАВ":              ("Авансы выданные", "дали в долг, вернёт 01.07.2026"),
    "ПЫЖОВ":                ("ИТ и техподдержка", "ИТ"),
    "МЕДВЕДЕВ":             ("ИТ и техподдержка", "техподдержка таблиц"),
    "ВЫМПЕЛКОМ":            ("Связь и интернет", "мобильная связь (Билайн)"),
    "ОФИСМАГ":              ("Канцтовары, вода и хозтовары", "канцтовары"),
    "ВСЕИНСТРУМЕНТЫ":       ("Канцтовары, вода и хозтовары", "инструмент / хозтовары"),
    "КРИСТАЛЛ":             ("Канцтовары, вода и хозтовары", "питьевая вода"),
    "ХЭДХАНТЕР":            ("Подбор персонала", "подбор персонала (hh.ru)"),
    "ТРАНС МЕД":            ("Прочие услуги и расчёты", "медкомиссия"),
    "АВТОКАР":              ("Прочие услуги и расчёты", "погрузочная техника"),
    "ГЛОНАСС":              ("Прочие услуги и расчёты", "мониторинг транспорта"),
    "МАРОВ":                ("Ремонт и обслуживание авто", "двигатель ГАЗ Next"),
    "БРЯНСКЗАПЧАСТЬ":       ("Ремонт и обслуживание авто", "запчасти / ТО"),
    "МОСИН":                ("Ремонт и обслуживание авто", "ТО Газель"),
    "АЛЬЯНС ЭКО":           ("ИТ и техподдержка", "лицензии ЭТП"),
    "ЧЕПИКОВА":             ("Прочие услуги и расчёты", "хранение автотранспорта"),
    "БИРЮКОВ":              ("Канцтовары, вода и хозтовары", "пропан / газ"),
}

def classify(raw, docs_text):
    up = raw.upper()
    for key, (cat, cmt) in CMAP.items():
        if key in up:
            return cat, cmt
    if "аренд" in docs_text.lower() or "аренд" in raw.lower():
        return "Аренда", "аренда"
    return "Прочие услуги и расчёты", ""

# ---------- ВВОД ОСТАТКОВ из ОСВ ----------
def parse_opening():
    ws = openpyxl.load_workbook(SRC, data_only=True).active
    skip_exact = {"60", "60.01", "60.02", "Счет", "Контрагенты", "Договоры"}
    def is_doc_row(n):
        low = n.lower()
        return low.startswith(("договор", "без договор", "основн", "№")) or re.match(r"^\s*[№\d]", n) is not None
    out, cur = [], None
    for r in ws.iter_rows(values_only=True):
        name = r[0]
        if not isinstance(name, str) or not name.strip():
            continue
        n = name.strip()
        if n in skip_exact:
            continue
        low = n.lower()
        if n.startswith('ООО "ЭКОГРАД') or any(k in low for k in ("оборотно", "выводимые", "единица", "ответствен", "должность")):
            continue
        cred_end = r[6] if isinstance(r[6], (int, float)) else None
        if is_doc_row(n):
            if cur is not None:
                cur["docs"].append([n, round(cred_end or 0)])
            continue
        cur = {"name": n.rstrip("*").strip(), "raw": n, "opening": round(cred_end or 0), "docs": []}
        out.append(cur)
    for c in out:
        c["cat"], c["cmt"] = classify(c["raw"], " ".join(d[0] for d in c["docs"]))
    return out

# создаём/загружаем остатки (фиксируются один раз)
os.makedirs(SRC_DIR, exist_ok=True)
if os.path.exists(OPEN_FILE):
    opening = json.load(open(OPEN_FILE, encoding="utf-8"))["contractors"]
    # переприменяем категории/комментарии из CMAP (остатки-суммы не трогаем)
    for c in opening:
        c["cat"], c["cmt"] = classify(c["raw"], " ".join(d[0] for d in c["docs"]))
else:
    opening = parse_opening()
    if os.path.exists(SRC):
        shutil.copy2(SRC, os.path.join(SRC_DIR, f"офис_долг_{OPEN_AS_OF}.xlsx"))
    json.dump({"as_of": OPEN_AS_OF, "source": "офис долг.xlsx (ОСВ сч.60 на 18.06.2026)",
               "contractors": opening, "total": sum(c["opening"] for c in opening)},
              open(OPEN_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------- НАСЛОЕНИЕ движений по счетам ----------
# Оплаты беру из банковских выписок и кладу сюда: запись
# {"date","contractor","kind":"оплата"|"начисление","amount","account","note"}
ledger = json.load(open(LEDGER_FILE, encoding="utf-8")) if os.path.exists(LEDGER_FILE) else []
if not os.path.exists(LEDGER_FILE):
    json.dump([], open(LEDGER_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# индекс контрагентов
state = {c["name"]: {**c, "total": c["opening"], "moves": []} for c in opening}
def find(name):
    if name in state:
        return state[name]
    up = name.upper()
    for k, v in state.items():
        if up in k.upper() or k.upper() in up:
            return v
    return None
for e in ledger:
    c = find(e["contractor"])
    if c is None:  # новый контрагент из движения
        cat, cmt = classify(e["contractor"], "")
        c = {"name": e["contractor"], "raw": e["contractor"], "opening": 0,
             "docs": [], "cat": e.get("category", cat), "cmt": cmt, "total": 0, "moves": []}
        state[e["contractor"]] = c
    amt = round(e["amount"])
    c["total"] += amt if e["kind"] == "начисление" else -amt
    c["moves"].append(e)
contractors = [c for c in state.values() if round(c["total"]) != 0 or c["opening"]]

# ---------- КРЕДИТНЫЕ ОБЯЗАТЕЛЬСТВА (банк) — сверено с выписками Уралсиба ----------
# Долг задаётся напрямую (остаток выборки). Движения по договору после 19.06: выдача +, гашение −.
CREDIT_OBLIGATIONS = [
    {"name": "Кредит ВКЛ №13 (Уралсиб)", "debt": 7_338_000,
     "doc": "договор 0235-GD1/00013", "cmt": "остаток 7 338 000 (8 038 000 − выдача 700 000 по выписке 29.06)"},
    {"name": "Овердрафт №23 (Уралсиб)",
     "debt": 11_600_000 - 126_391,                     # долг = выбрано = лимит 11 600 000 − свободный остаток 126 391
     "doc": "договор 0235-8G1/00023",
     "cmt": "долг 11 473 609 = лимит 11 600 000 − свободный остаток 126 391 (гашение 123 115 по выписке 01.07)"},
]
for co in CREDIT_OBLIGATIONS:
    debt = round(co["debt"])
    contractors.append({"name": co["name"], "raw": co["name"], "opening": 0,
        "docs": [[co["doc"], debt]], "cat": "Кредитные обязательства",
        "cmt": co["cmt"], "total": debt, "moves": []})

AS_OF = "2026-07-02"   # отчёт «на утро» (по запросу)

# ---------- ПРОЧИЕ ДОЛГИ (лизинг, аренда техники, разовые) ----------
# Лизинг ВТБ (Газели): в «Долг» — помесячный платёж; в комментарии — общая сумма до 27.12.2026.
_am, _ad = int(AS_OF[5:7]), int(AS_OF[8:10])
lease_months = (12 - _am + 1) - (1 if _ad > 27 else 0)
lease_total = round(448_006.84 * lease_months)
_lease_total_str = f"{lease_total:,}".replace(",", " ")
EXTRA_DEBTS = [
    {"name": "Лизинг ВТБ (Газели)", "total": 0, "cat": "Лизинг",
     "doc": "лизинг ВТБ", "cmt": "оплачено 25.06 (срок 27.06): 244 360 + 140 000 = 384 360; следующий 27.07"},
    {"name": "Бондарев Даниил Викторович", "total": 305_000, "cat": "Аренда техники",
     "doc": "аренда ломовоза", "cmt": "аренда ломовоза"},
    {"name": "ОБК", "total": round(1_524_204.44), "cat": "Материалы и оборудование",
     "doc": "гофраролики", "cmt": "за гофраролики"},
    {"name": "Пономарёв", "total": 180_000, "cat": "Логистика / земля",
     "doc": "логистика, зем. участок", "cmt": "логистика / земельный участок"},
]
for ed in EXTRA_DEBTS:
    contractors.append({"name": ed["name"], "raw": ed["name"], "opening": 0,
        "docs": [[ed["doc"], ed["total"]]], "cat": ed["cat"],
        "cmt": ed["cmt"], "total": ed["total"], "moves": []})

# Оплаты за услуги/аренду — показываем ОТДЕЛЬНОЙ нижней строкой (в долг НЕ входят, контрагентам долг не уменьшают)
SERVICE_PAID = [
    ("ИП Исаев", 150000, "предоплата за биг-бэг (25.06)"),
    ("ЛИКАРД", 30000, "аванс ГСМ/нефтепродукты (25.06)"),
    ("Ингосстрах", 25467, "страховая премия по полису (25.06)"),
    ("Комиссии банка", 4124, "РКО + карты (25.06)"),
    ("Комиссии банка", 2799, "РКО + переводы + карты (26.06)"),
    ("Интернет-решения", 2144, "фильтр угольный (26.06)"),
    ("ЛИКАРД", 20000, "аванс ГСМ/нефтепродукты (29.06)"),
    ("Комиссии банка", 5336, "выдача наличных + РКО + переводы (29.06)"),
    ("РН-КАРТ", 30000, "предоплата ГСМ (30.06)"),
    ("Автодор", 7000, "платные дороги (30.06)"),
    ("Проценты по кредиту", 64436, "проценты Уралсиб ВКЛ/овердрафт (30.06)"),
    ("Комиссии банка", 18823, "гашение комиссии овердрафта 13 179 + РКО/наличные 5 644 (30.06)"),
    ("ЛИКАРД", 25000, "ГСМ/нефтепродукты (01.07)"),
    ("РН-КАРТ", 10500, "предоплата ГСМ (01.07)"),
    ("ИП Макаркина", 40000, "услуги, сч.27 (выписка 01.07)"),
    ("Комиссии банка", 777, "комиссия за переводы Уралсиб (01.07)"),
    ("Комиссии банка", 1680, "пакет услуг «Самое важное» ВТБ ЭКОБРЯНСК …0775 (01.07)"),
    ("ГК Экосервис", 40000, "работа спецтехники, сч.328 (выписка 01.07)"),
]
SERVICE_PAID_TOTAL = round(sum(a for _, a, _ in SERVICE_PAID))

GRAND = round(sum(c["total"] for c in contractors))
_y, _m, _d = AS_OF.split("-")
OUT = os.path.join(OUT_DIR, f"{OUT_BASE} на утро {_d}.{_m}.{_y}.xlsx")

# ---------- РЕНДЕР (стиль ЭКОГРАД) ----------
thin = Side(style="thin", color="D1FAE5"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
RUB = '#,##0" ₽"'
G_DARK="14532D"; G_HEAD="166534"; G_ALT="F0FDF4"; G_HL="DCFCE7"; G_TXT="14532D"
LOGO = os.path.join(ROOT, "..", "price-analytics", "logo", "ecograd-full.png")
MONTHS=["","января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"]
def date_ru(iso): y,m,d=iso.split("-"); return f"{int(d)} {MONTHS[int(m)]} {y} г."

out = openpyxl.Workbook(); w = out.active; w.title = "Услуги и аренда"
NC = 5
def banner(ws,title,ncols,extra=""):
    lastc=chr(ord("A")+ncols-1)
    ws.merge_cells(f"A1:{chr(ord('A')+ncols-2)}1")
    cd=ws.cell(1,ncols); cd.value="на утро "+date_ru(AS_OF); cd.font=Font(bold=True,size=12,color=G_DARK)
    cd.alignment=Alignment(horizontal="right",vertical="center"); cd.fill=PatternFill("solid",fgColor="FFFFFF")
    c=ws["A1"]; c.value=title; c.font=Font(bold=True,size=15,color=G_DARK)
    c.alignment=Alignment(horizontal="center",vertical="center"); c.fill=PatternFill("solid",fgColor="FFFFFF")
    ws.row_dimensions[1].height=54
    for jj in range(1,ncols+1): ws.cell(1,jj).border=Border(bottom=Side(style="thick",color=G_HEAD))
    try:
        img=XLImage(LOGO); img.height=46; img.width=44; ws.add_image(img,"A1")
    except Exception: pass
    ws.merge_cells(f"A2:{lastc}2")
    c2=ws["A2"]; c2.value="ООО «ЭКОГРАД» · ИНН 3257071351 · г. Брянск"+(" · "+extra if extra else "")
    c2.font=Font(italic=True,size=9.5,color="6B7280"); c2.alignment=Alignment(horizontal="center")
    ws.row_dimensions[2].height=18
    ws.merge_cells(f"A3:{lastc}3")
    c3=ws["A3"]; c3.value="Дата отчёта: "+date_ru(AS_OF)
    c3.font=Font(bold=True,size=11,color=G_HEAD); c3.alignment=Alignment(horizontal="center",vertical="center")
    c3.fill=PatternFill("solid",fgColor="ECFDF5")
    for jj in range(1,ncols+1): ws.cell(3,jj).fill=PatternFill("solid",fgColor="ECFDF5")
    ws.row_dimensions[3].height=20; ws.sheet_view.showGridLines=False

banner(w,"КОМУ МЫ ДОЛЖНЫ — УСЛУГИ И АРЕНДА",NC,"ОСВ сч.60 · офис")
COLS=["Контрагент","Договор / основание","Категория","Долг (₽)","Комментарий"]
LEFTS={1,2,5}
for j,c in enumerate(COLS,1):
    cell=w.cell(4,j,c); cell.font=Font(bold=True,color="FFFFFF",size=10.5)
    cell.fill=PatternFill("solid",fgColor=G_HEAD); cell.border=bd
    cell.alignment=Alignment(horizontal="left" if j in LEFTS else "center",vertical="center",wrap_text=True)
w.row_dimensions[4].height=28
ALT=PatternFill("solid",fgColor=G_ALT); HLF=PatternFill("solid",fgColor=G_HL)

def doc_label(c):
    parts=[d[0] for d in c["docs"] if d[0].lower() not in ("основной договор","без договора","основной")]
    if not parts: parts=[d[0] for d in c["docs"]]
    return "; ".join(parts) if parts else "—"

# плоский список — по контрагентам, сортировка по сумме долга
r=5; i=0
for c in sorted(contractors, key=lambda x:-round(x["total"])):
    vals=[c["name"], doc_label(c), c["cat"], round(c["total"]), c["cmt"]]
    for j,v in enumerate(vals,1):
        cell=w.cell(r,j,v); cell.border=bd
        if i%2: cell.fill=ALT
        if j==1: cell.font=Font(bold=True,color=G_TXT,size=10)
        elif j==2: cell.font=Font(color="6B7280",size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
        elif j==3: cell.font=Font(color="166534",size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
        elif j==4: cell.number_format=RUB; cell.alignment=Alignment(horizontal="right"); cell.font=Font(bold=True,color=G_TXT); cell.fill=HLF
        else: cell.font=Font(color="6B7280",size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
    w.row_dimensions[r].height=22; r+=1; i+=1

w.merge_cells(start_row=r,start_column=1,end_row=r,end_column=3)
cg=w.cell(r,1,"ВСЕГО КОМУ МЫ ДОЛЖНЫ (услуги и аренда)"); cv=w.cell(r,4,GRAND)
w.merge_cells(start_row=r,start_column=4,end_row=r,end_column=5)
for j in range(1,NC+1): w.cell(r,j).fill=PatternFill("solid",fgColor=G_DARK); w.cell(r,j).border=bd
cg.font=Font(bold=True,color="FFFFFF",size=13); cg.alignment=Alignment(horizontal="left",vertical="center")
cv.font=Font(bold=True,color="FFFFFF",size=13); cv.number_format=RUB; cv.alignment=Alignment(horizontal="right")
w.row_dimensions[r].height=30; r+=1

# Нижняя строка: оплаты за услуги (справочно, в долг НЕ входят)
if SERVICE_PAID:
    for nm, am, cm in SERVICE_PAID:
        c1=w.cell(r,1,nm); w.merge_cells(start_row=r,start_column=1,end_row=r,end_column=3)
        c4=w.cell(r,4,round(am)); c5=w.cell(r,5,cm)
        for j in range(1,NC+1): w.cell(r,j).border=bd; w.cell(r,j).fill=PatternFill("solid",fgColor="F1F5F9")
        c1.font=Font(color="475569",size=10); c1.alignment=Alignment(horizontal="left")
        c4.number_format=RUB; c4.alignment=Alignment(horizontal="right"); c4.font=Font(color="475569",size=10)
        c5.font=Font(color="6B7280",size=9); c5.alignment=Alignment(horizontal="left")
        r+=1
cs1=w.cell(r,1,"Оплачено за услуги/аренду за период (справочно — в долг не входит)")
w.merge_cells(start_row=r,start_column=1,end_row=r,end_column=3)
cs4=w.cell(r,4,SERVICE_PAID_TOTAL); w.merge_cells(start_row=r,start_column=4,end_row=r,end_column=5)
for j in range(1,NC+1): w.cell(r,j).fill=PatternFill("solid",fgColor="475569"); w.cell(r,j).border=bd
cs1.font=Font(bold=True,color="FFFFFF",size=11); cs1.alignment=Alignment(horizontal="left",vertical="center")
cs4.font=Font(bold=True,color="FFFFFF",size=11); cs4.number_format=RUB; cs4.alignment=Alignment(horizontal="right")
w.row_dimensions[r].height=22

for col,wd in zip("ABCDE",[34,38,22,16,28]): w.column_dimensions[col].width=wd
w.freeze_panes="A5"

# Лист 2 — движение по счетам (если есть)
if ledger:
    w2=out.create_sheet("Движение по счетам"); NC2=5
    banner(w2,"ДВИЖЕНИЕ ПО СЧЕТАМ",NC2,"оплаты и начисления")
    C2=["Дата","Контрагент","Тип","Сумма (₽)","Счёт / комментарий"]
    for j,c in enumerate(C2,1):
        cell=w2.cell(4,j,c); cell.font=Font(bold=True,color="FFFFFF",size=10.5)
        cell.fill=PatternFill("solid",fgColor=G_HEAD); cell.border=bd
        cell.alignment=Alignment(horizontal="left" if j in (2,5) else "center",vertical="center",wrap_text=True)
    w2.row_dimensions[4].height=28; rr=5; i=0
    for e in sorted(ledger, key=lambda x:x["date"]):
        pay = e["kind"]=="оплата"
        note = " · ".join(x for x in (e.get("account",""), e.get("note","")) if x)
        vals=[e["date"][8:]+"."+e["date"][5:7]+"."+e["date"][:4], e["contractor"], e["kind"],
              (-round(e["amount"]) if pay else round(e["amount"])), note]
        for j,v in enumerate(vals,1):
            cell=w2.cell(rr,j,v); cell.border=bd
            if i%2: cell.fill=ALT
            if j==1: cell.alignment=Alignment(horizontal="center"); cell.font=Font(color="374151",size=9.5)
            elif j==2: cell.font=Font(bold=True,color=G_TXT,size=10)
            elif j==3: cell.alignment=Alignment(horizontal="center"); cell.font=Font(bold=True,color="15803D" if pay else "B91C1C",size=9.5)
            elif j==4: cell.number_format='+#,##0" ₽";-#,##0" ₽"'; cell.alignment=Alignment(horizontal="right"); cell.font=Font(bold=True,color="15803D" if pay else "B91C1C")
            else: cell.font=Font(color="6B7280",size=9); cell.alignment=Alignment(horizontal="left",wrap_text=True)
        w2.row_dimensions[rr].height=22; rr+=1; i+=1
    for col,wd in zip("ABCDE",[12,30,12,16,40]): w2.column_dimensions[col].width=wd
    w2.freeze_panes="A5"

out.save(OUT)

# ---------- копия в папку «Ежедневные отчёты за <месяц>» на рабочем столе ----------
MNOM=["","январь","февраль","март","апрель","май","июнь","июль","август","сентябрь","октябрь","ноябрь","декабрь"]
DAILY_DIR = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[int(AS_OF.split('-')[1])]}")
os.makedirs(DAILY_DIR, exist_ok=True)
shutil.copy2(OUT, os.path.join(DAILY_DIR, os.path.basename(OUT)))

# дата файла = дате отчёта (для сортировки папки по дате)
_cyc_ts = __import__("time").mktime((int(AS_OF[:4]),int(AS_OF[5:7]),int(AS_OF[8:10]),12,0,0,0,0,-1))
os.utime(os.path.join(DAILY_DIR, os.path.basename(OUT)), (_cyc_ts,_cyc_ts))
print("копия ->", DAILY_DIR)

# ---------- состояние ----------
bycat = {}
for c in contractors:
    bycat[c["cat"]] = bycat.get(c["cat"], 0) + round(c["total"])
json.dump({"as_of": AS_OF, "opening_as_of": OPEN_AS_OF, "grand_total": GRAND,
           "by_category": bycat,
           "contractors": [{"name": c["name"], "cat": c["cat"], "opening": c["opening"],
                            "total": round(c["total"]), "cmt": c["cmt"]}
                           for c in sorted(contractors, key=lambda x:-round(x["total"]))]},
          open(STATE_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("OK:", os.path.basename(OUT), "| на", AS_OF)
print("Контрагентов:", len(contractors), "| ВСЕГО:", GRAND, "₽", "| движений:", len(ledger))
for c in sorted(contractors, key=lambda x:-round(x["total"])):
    print(f"  {c['name']}: {round(c['total'])} ₽  [{c['cat']}]")
