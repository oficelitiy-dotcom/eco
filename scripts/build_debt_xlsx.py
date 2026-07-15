#!/usr/bin/env python3
"""Сборка «Сверка долгов — 2 варианта.xlsx»:
 - Лист 1 «Вариант 2 (доведён)»: вх.долг + отгрузка − оплата = долг (сходится с файлом «Долги НАМ»).
 - Лист 2 «График оплат (объедин.)»: оплаты, объединённые по дате оплаты + покупателю, даты по убыванию.
Срок оплаты ББФ/Промсталь = 27 дн., остальные — из TERM."""
import openpyxl, os, re, json, urllib.request, datetime
from collections import defaultdict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
home = os.path.expanduser("~")
# TODAY = текущий день (дата отчёта, «на утро»); TO = предыдущий день (данные за него)
FROM, TO, TODAY = "2026-05-03", "2026-07-14", "2026-07-15"
DEBT_FILE = home + "/Downloads/Долги с 03.05 по 17.06 на утро от  03.06.2026 НАМ.xlsx"
_dstr = TODAY[8:] + "." + TODAY[5:7] + "." + TODAY[:4]   # 17.06.2026
OUT = home + f"/Downloads/Ежедневный отчёт по покупателям — {_dstr}.xlsx"

TERM = {"ББФ": 27, "Промсталь": 27, "ОБК": 14, "ДПЛ Полимер": 5, "Кастор-К": 10, "Л-Пак": 14, "Техинвест": 30,
        "ТД Бумкард": 5, "Создатель": 5, "Рустара": 14, "Рециклен": 7, "ПЗБМ": 30, "Полимерика": 14,
        "Вторсырье": 60, "РЗП": 14, "Технопласт": 7, "Россош Экопласт": 5, "ИП Фиалкаускас": 3, "Софтекс": 5,
        "Экотрейдресурс": 10, "ССК": 7, "Пролетарий": 7, "ПСК Геодор": 14, "Ресайкл Полимер Групп": 14}
INN = {"3254005978": "ББФ", "4015004527": "ДПЛ Полимер", "6732162970": "Кастор-К", "4825047455": "Л-Пак",
       "5751051368": "ОБК", "4028051436": "ПЗБМ", "7751276020": "Промсталь", "7727181433": "Рециклен",
       "9728061252": "Рустара", "3627033307": "Россош Экопласт", "4000005077": "Создатель", "5751037349": "Техинвест",
       "7751146373": "Технопласт МСК", "3123330702": "Вторсырье", "6700039879": "Полимерика",
       "575207302703": "ИП Фиалкаускас", "5754023545": "Софтекс",
       "3662216906": "Экотрейдресурс", "6312187309": "ССК", "4025083912": "Технопласт",
       "9721064984": "ТД Бумкард", "6800008641": "Ресайкл Полимер Групп", "3229000246": "Пролетарий",
       "6449033966": "ПСК Геодор"}

def nk(s): return re.sub(r"[-\s]+", "", str(s).lower().replace("ё", "е"))
def canon(name):
    n = nk(name)
    for pre, res in [("промсталь", "Промсталь"), ("техинвест", "Техинвест"), ("рустара", "Рустара"),
                     ("гофратара", "Гофратара"), ("касторк", "Кастор-К"), ("дплполимер", "ДПЛ Полимер")]:
        if n.startswith(pre): return res
    if n == "обк": return "ОБК"
    if n == "ббф": return "ББФ"
    if n.startswith("пэбм") or n.startswith("пзбм"): return "ПЗБМ"
    if n in ("тдбумкард", "тдбумкарт"): return "ТД Бумкард"
    if n == "лпак": return "Л-Пак"
    return str(name).strip()
# Недельный якорь = СРЕДА (пн=0..ср=2) — граница недели у ББФ и Промсталь одинаковая.
# ББФ платит в среду; Промсталь — тот же цикл (27 дн), но оплата на день позже, в четверг (+1).
WEEKLY = {"ББФ": 2, "Промсталь": 2}
WEEKLY_OFFSET = {"Промсталь": 1}      # Промсталь платит в четверг (среда + 1 день)
# Срок в БАНКОВСКИХ (рабочих) днях — считаем только будни. Остальные — календарные дни.
BANK_DAYS = {"Экотрейдресурс", "ОБК", "Кастор-К", "Россош Экопласт", "ДПЛ Полимер", "ССК", "Рециклен"}

def paydate(iso, buyer):
    days = TERM.get(buyer, 30)
    d0 = datetime.date(*map(int, iso.split("-")))
    if buyer in WEEKLY:                                                            # ББФ/Промсталь — недельный цикл
        d = d0 + datetime.timedelta(days=days)
        d = d + datetime.timedelta(days=(WEEKLY[buyer] - d.weekday()) % 7)         # → среда (граница недели)
        d = d + datetime.timedelta(days=WEEKLY_OFFSET.get(buyer, 0))               # Промсталь → четверг
    elif buyer in BANK_DAYS:                                                       # срок в рабочих днях (пропускаем сб/вс)
        d = d0; cnt = 0
        while cnt < days:
            d = d + datetime.timedelta(days=1)
            if d.weekday() < 5: cnt += 1
    else:                                                                          # календарные дни
        d = d0 + datetime.timedelta(days=days)
        if d.weekday() >= 5: d = d + datetime.timedelta(days=7 - d.weekday())      # выходной → понедельник
    return d.isoformat()
def ru(iso): return iso[8:] + "." + iso[5:7] + "." + iso[:4]
def ddmm(iso): return iso[8:] + "." + iso[5:7]

# БАЗА долга — вчерашний верный отчёт = реестр «Долги на 17» (по покупателю).
# Каждый день: база + отгрузки за день − оплаты за день (движения применяются ниже).
ws = openpyxl.load_workbook(DEBT_FILE, data_only=True)["Отгрузки перевозки"]
base = defaultdict(float); ins = False
for row in ws.iter_rows(values_only=True):
    v = list(row) + [None]*8; a, debt = v[0], v[4]
    if isinstance(a, str) and "Долги на 17" in a: ins = True; continue
    if isinstance(a, str) and "Общая сумма" in a: ins = False; continue
    if ins and a is not None and isinstance(debt, (int, float)): base[canon(a)] += debt
base.pop("Кастор-К", None)   # отгрузка 04.06 оплачена 16.06 (сч 158) — в реестре «на утро» ещё висела
xl = defaultdict(float)

# ДВИЖЕНИЯ ЗА ДЕНЬ (предоставленные данные за предыдущий день, TO):
#   отгрузки за день — акты, которые внесли (помечены vehicle 'акт …'); оплаты — за TO.
# Накопленные движения с реестра «на 17» по TO (для долга): ББФ = 586852(17.06)+1587456(18.06)+395166(19.06)+427970(22.06)
# +отгрузки 26–28.06: ББФ +1 129 352, Промсталь +414 214, ИП Фиалкаускас 613 214 (новый покупатель, пластик)
MOV_SHIP = {"ББФ": 5385105, "Техинвест": 859843, "Ресайкл Полимер Групп": 525130, "Промсталь": 2867541, "Россош Экопласт": 1515307, "Софтекс": 252662, "ИП Фиалкаускас": 613214, "ИП Баладин": 204300, "Рустара": 2202635, "Технопласт": 123840, "ТД Бумкард": 332253}  # Промсталь +02.07 Коломинский +03.07 Орион +09.07 Сергиево 449 991 (18189+18545 ×12,25 полигон, засор); Россош +09.07 плёнка 787 111 (пвд 11214×43 + стрейч 9296×32,8); Техинвест плёнка; ТД Бумкард архив
# оплаты с реестра: ДПЛ 152581(19.06); 22.06 — Промсталь 442149, ТД Бумкард 316584, ПЗБМ 257750
MOV_PAY  = {"ББФ": 4114306, "Промсталь": 1482010, "ТД Бумкард": 648837, "ПЗБМ": 257750, "Техинвест": 943200, "ИП Фиалкаускас": 613214, "ИП Баладин": 204300, "Ресайкл Полимер Групп": 400000, "Технопласт": 123840, "Россош Экопласт": 728000, "Софтекс": 252662}  # Гофратара 02.07 → 0; 06.07: Техинвест +700 000, Ресайкл +100 000; Россош/РЭП сч.167: 300 000 (03.07) + 200 000 (07.07) + 228 000 (09.07) = 728 000; Ресайкл +50 000 (10.07 акт сверки) = 400 000; ТД Бумкард +332 253 (10.07 архив) = 648 837 (архив закрыт; переплата −316 584 от старого цикла — сверить с 1С)

# Старые долги — покупатели, которые не платят (без срока, без даты отгрузки)
OLD = {"Полиар": 207519, "Техком": 263676, "Кубаньэкопродукт": 63679,
       "ИП Яицкая": 200000, "ИП Зарубин": 150, "УТБО": 70784}   # Зарубин 10150−10000 оплата 29.06; Яицкая −24508 (взаимозачёт №22); УТБО 110 784 − оплата 40 000 (01.07, за литник стрейч)

# Авансы подразделений (полный список — на 1-м листе)
ADV = {"Кравцова": 1893747, "Шоссейная": 4704857, "Клинцы": 0, "Бурова (Орёл)": 597785}
# Изменения авансов ЗА ДАТУ ОТЧЁТА (для сводки на 2-м листе): подразделение -> (было, стало)
ADV_CHANGES = {}   # авансы за 15.07 не менялись

# Долги по логистике — транспортные услуги, которые МЫ оказали (дебиторка)
LOG = {"ООО Скайлайн": 40000, "ООО Спецтехтранс": 36000, "ООО Транс-Север": 30240}

# взаимозачёты из 2-го блока файла (правая часть, пометка «взаимозачет» в кол. F)
offset = defaultdict(float)
for row in ws.iter_rows(values_only=True):
    v = list(row) + [None]*8
    if isinstance(v[5], str) and "взаимозач" in v[5].lower() and v[3] and isinstance(v[4], (int, float)):
        offset[canon(v[3])] += v[4]

# --- отгрузки приложения ---
code = open("src/app/office/page.tsx", encoding="utf-8").read()
seg = code[code.index("const DEFAULT_SHIPMENTS"):code.index("\n]", code.index("const DEFAULT_SHIPMENTS"))]
pat = re.compile(r"date: '([^']+)',\s*supplier:[^,]*,\s*counterparty: '([^']*)',\s*fraction: '([^']*)',\s*vehicle: '[^']*',\s*transitPrice: [\d.-]+,\s*weight: ([\d.]+),\s*price: ([\d.]+),\s*amount: ([^,}\n]+)")
def amt_val(e):
    e = e.strip()
    mm = re.match(r"Math\.round\(\s*([\d.]+)\s*\*\s*([\d.]+)\s*\)", e)
    if mm: return round(float(mm.group(1)) * float(mm.group(2)))
    try: return float(e)
    except Exception: return 0
ships = []
for m in pat.finditer(seg):
    d, cp, fr, w, pr, am = m.groups(); b = canon("ББФ" if nk(cp) == nk("Экобрянск") else cp)
    if FROM <= d <= TO: ships.append({"date": d, "buyer": b, "fr": fr, "amt": amt_val(am)})

# --- поступления + «оплачено по дату» из назначений платежей ---
import datetime as _dt
def _mkd(g):
    dd, mm, yy = g; yy = int(yy); yy = 2000 + yy if yy < 100 else yy
    try: return _dt.date(yy, int(mm), int(dd)).isoformat()
    except Exception: return None
def covered(pp):
    s = pp.replace("ё", "е").replace("¹", "N")
    # период «с X по Y» → берём Y
    m = re.search(r"период\s*с\s*\d{2}[./]\d{2}[./]\d{2,4}.{0,5}по\s*(\d{2})[./](\d{2})[./](\d{2,4})", s, re.I)
    if m: return _mkd(m.groups())
    # счёт/УПД/№ N от ДД.ММ — может быть несколько, берём максимальную дату
    dates = []
    for mm in re.finditer(r"(?:сч[ет]*[ауе]?|упд|по)\s*N?\s*\d+[\s,]*(?:от\s*)?(\d{1,2})[./](\d{2})[./](\d{2,4})", s, re.I):
        dt = _mkd(mm.groups())
        if dt: dates.append(dt)
    return max(dates) if dates else None
d = json.loads(urllib.request.urlopen("http://localhost:3000/api/bank", timeout=30).read())
shipnames = set(s["buyer"] for s in ships); pay = defaultdict(float); paid_through = {}
for t in d["transactions"]:
    if t["credit"] <= 0 or not (FROM <= t["date"] <= TO): continue
    inn = t.get("counterpartyInn", ""); b = INN.get(inn)
    if not b:
        tn = nk(t["counterparty"])
        for s in shipnames:
            if len(nk(s)) >= 4 and (nk(s) in tn or tn in nk(s)): b = s; break
    if b:
        pay[b] += t["credit"]
        cd = covered(t["purpose"])
        if cd and (b not in paid_through or cd > paid_through[b]): paid_through[b] = cd
# Ручная корректировка «оплачено до»: Промсталь сделал лишь ЧАСТИЧНУЮ оплату счёта от 29.05,
# поэтому авто-дата завышена. По реестру неоплачены отгрузки с 14.05 → ставим 13.05.
paid_through["Промсталь"] = "2026-05-13"
# ББФ: авто-дата из назначения (~25.06) помечала смешанные май-июнь партии «оплачено» и прятала
# июньские машины в «остаток без даты». Отдаём закрытие ФИФО-механизму по СУММЕ (строки ниже):
# ставим paid_through ДО отгрузок → излишек (реализация 21,28М − долг 12,19М = 9,09М) сам гасит
# самые старые машины, а неоплаченными датированно остаются свежие на ровно 12,19М (остаток → 0).
paid_through["ББФ"] = "2026-05-03"
# ББФ — СВЕРЕНО С 1С на 30.06: карточка счёта 62.01 ЭКОГРАД (нач.01.06 4 900 958 + реализация
# 7 081 869 − оплата 4 679 238 = 7 303 589) + ОСВ ЭКОБРЯНСК 4 353 604 = ИТОГО 11 657 193.
# base подбираем так, чтобы итог (base + MOV_SHIP − MOV_PAY) = 1С + новые акты 30.06.
# +11 актов ББФ 30.06 (макулатура МС-5Б, 17 900 кг × 11,10 = 198 690) — их НЕ было в 1С на момент карточки/ОСВ.
base["ББФ"] = (10_764_796 + 1_425_373 + 1_196_548 + 970_129 + 411_252 - 2_021_810 + 636_933 + 427_176 + 1_123_441 + 511_582) - MOV_SHIP.get("ББФ", 0) + MOV_PAY.get("ББФ", 0)   # ЯКОРЬ 1С на 02.07; +отгр 03–09.07; +09.07 636 933; +10.07 427 176; +13.07 1 123 441 (картон 22940×12,10 + тюк 64570×13,10: Экобрянск+Комоза+Технопарк+ГлобалТрейд+Максим)
base["ОМП"] = 0   # плёнка 07.07 734 391 − оплата 13.07 734 391 (сч.188) → закрыт в ноль
# ОБК: итоговый долг с уже заложенным взаимозачётом (задан пользователем) — offset не применяем.
base["ОБК"] = 7215611   # 8 215 611 − оплата 09.07 1 000 000 (сч. по дог. М-11112021/1, макулатура)
base["ДПЛ Полимер"] = 0   # СВЕРЕНО 1С ОСВ 62.01: реализация 462 981 − оплаты 279 845 (03.06 127 264 + 19.06 152 581) = 183 136 (было ошибочно 0)
# Гофратара: СВЕРЕНО с 1С сч.62.01 на 14.07 — долг 0 (в ведомости отсутствует). Убрано ошибочное 787 747.
base["Гофратара"] = 0
# Техинвест: СВЕРЕНО с 1С 62.01 на 14.07 (Техинвест Плюс 1 181 685) — опережения нет.
base["Техинвест"] = 1_181_685 - MOV_SHIP.get("Техинвест", 0) + MOV_PAY.get("Техинвест", 0)
# Рустара — СВЕРЕНО С 1С (карточка 62.01 на 30.06): 1 659 715 (старый долг погашен до 0, весовые 25/29/30-О023МХ46);
# +весовой Р164ВС32 546 720 ещё НЕ проведён в 1С. base подобран так, чтобы итог = 1 659 715 + 546 720 = 2 206 435.
base["Рустара"] = 2_914_355 - MOV_SHIP.get("Рустара", 0) + MOV_PAY.get("Рустара", 0)   # СВЕРЕНО с 1С 62.01 на 14.07 (Рустара Плюс 2 914 355) — опережения нет
base["Промсталь"] = (2_356_884 + 447_750 + 449_991 - 189_414 + 669_744 + 992_731 + 222_950) - MOV_SHIP.get("Промсталь", 0) + MOV_PAY.get("Промсталь", 0)   # ...+10.07 полигон 669 744; +13.07 992 731 (Орион полигон 36665×12,25 = 449 146 + банка жесть 5177×105 = 543 585)
# Скайлайн убран из покупателей — это долг логистики/услуги, не продажа сырья (по указанию юзера 07.07).
# Пролетарий/ОРП/СПЕЦТЕХТРАНС/ТРАНС-СЕВЕР тоже не вносим.
# === ДОЛГ = ВЧЕРАШНИЙ (реестр) + ОТГРУЗКИ ЗА ДЕНЬ − ОПЛАТЫ ЗА ДЕНЬ ===
xl = defaultdict(float)
for b in set(list(base) + list(MOV_SHIP) + list(MOV_PAY)):
    debt = round(base.get(b, 0) + MOV_SHIP.get(b, 0) - MOV_PAY.get(b, 0))
    if debt > 0: xl[b] = debt
shipsum = defaultdict(float)
for s in ships: shipsum[s["buyer"]] += s["amt"]

# --- объединение оплат по (дата оплаты, покупатель) ---
grp = defaultdict(lambda: {"amt": 0, "frs": [], "dmin": "9", "dmax": "0"})
for s in ships:
    pd = paydate(s["date"], s["buyer"]); g = grp[(pd, s["buyer"])]
    g["amt"] += s["amt"]; g["dmin"] = min(g["dmin"], s["date"]); g["dmax"] = max(g["dmax"], s["date"])
    if s["fr"] not in g["frs"]: g["frs"].append(s["fr"])

# --- workbook (зелёная тема + логотип ЭКОГРАД) ---
from openpyxl.drawing.image import Image as XLImage
out = openpyxl.Workbook(); del out["Sheet"]
import datetime
thin = Side(style="thin", color="D1FAE5"); bd = Border(left=thin, right=thin, top=thin, bottom=thin)
RUB = '#,##0" ₽"'
G_DARK = "14532D"; G_HEAD = "166534"; G_ALT = "F0FDF4"; G_HL = "DCFCE7"; G_TXT = "14532D"
LOGO = "price-analytics/logo/ecograd-full.png"

MONTHS_RU = ["", "января", "февраля", "марта", "апреля", "мая", "июня",
             "июля", "августа", "сентября", "октября", "ноября", "декабря"]
def date_ru(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS_RU[int(m)]} {y} г."

def banner(ws, title, ncols, extra=""):
    lastc = chr(ord("A") + ncols - 1)
    # заголовок слева-по-центру, дата — в правой ячейке первой строки
    if ncols >= 4:
        ws.merge_cells(f"A1:{chr(ord('A') + ncols - 2)}1")
        cd = ws.cell(1, ncols); cd.value = "на утро " + date_ru(TODAY)
        cd.font = Font(bold=True, size=14, color=G_DARK)
        cd.alignment = Alignment(horizontal="right", vertical="center"); cd.fill = PatternFill("solid", fgColor="FFFFFF")
    else:
        ws.merge_cells(f"A1:{lastc}1")
    c = ws["A1"]; c.value = title; c.font = Font(bold=True, size=17, color=G_DARK)
    c.alignment = Alignment(horizontal="center", vertical="center"); c.fill = PatternFill("solid", fgColor="FFFFFF")
    ws.row_dimensions[1].height = 56
    for jj in range(1, ncols + 1):
        ws.cell(1, jj).border = Border(bottom=Side(style="thick", color=G_HEAD))
    try:
        img = XLImage(LOGO); img.height = 48; img.width = 46; ws.add_image(img, "A1")
    except Exception:
        pass
    ws.merge_cells(f"A2:{lastc}2")
    c2 = ws["A2"]; c2.value = "ООО «ЭКОГРАД» · ИНН 3257071351 · г. Брянск" + (" · " + extra if extra else "")
    c2.font = Font(italic=True, size=9.5, color="6B7280"); c2.alignment = Alignment(horizontal="center")
    ws.row_dimensions[2].height = 18
    ws.sheet_view.showGridLines = False

def headrow(ws, cols, lefts):
    for j, c in enumerate(cols, 1):
        cell = ws.cell(4, j, c); cell.font = Font(bold=True, color="FFFFFF", size=10.5)
        cell.fill = PatternFill("solid", fgColor=G_HEAD); cell.border = bd
        cell.alignment = Alignment(horizontal="left" if j in lefts else "center", vertical="center", wrap_text=True)
    ws.row_dimensions[4].height = 28

ALT = PatternFill("solid", fgColor=G_ALT); HLF = PatternFill("solid", fgColor=G_HL)

# Лист 1 — Сверка долгов: активные (A/B) + старые долги отдельным блоком (D/E) + ВСЕГО
w = out.create_sheet("Сверка долгов")
banner(w, "ЕЖЕДНЕВНЫЙ ОТЧЁТ ПО ПОКУПАТЕЛЯМ", 11, "долги покупателей · сомнительная · логистика · авансы подразделений")

def hcell(rr, cc, txt, left, color=G_HEAD):
    cell = w.cell(rr, cc, txt); cell.font = Font(bold=True, color="FFFFFF", size=10.5)
    cell.fill = PatternFill("solid", fgColor=color); cell.border = bd
    cell.alignment = Alignment(horizontal="left" if left else "center", vertical="center", wrap_text=True)
hcell(4, 1, "Покупатель", True); hcell(4, 2, "Долг к оплате", False)
hcell(4, 4, "Сомнительная задолженность", True, "92400E"); hcell(4, 5, "Долг", False, "92400E")
hcell(4, 7, "Долг по логистике (наши услуги)", True, "7C2D12"); hcell(4, 8, "Долг", False, "7C2D12")
hcell(4, 10, "Аванс подразделения", True, "1D4ED8"); hcell(4, 11, "Сумма", False, "1D4ED8")
w.row_dimensions[4].height = 28

# долги по логистике (колонки G/H = 7/8)
tot_log = 0
for i, b in enumerate(sorted(LOG, key=lambda b: -LOG[b])):
    amt = round(LOG[b]); tot_log += amt; rr = 5 + i
    c7 = w.cell(rr, 7, b); c7.border = bd; c7.font = Font(bold=True, color="7C2D12")
    if i % 2: c7.fill = ALT
    c8 = w.cell(rr, 8, amt); c8.border = bd; c8.number_format = RUB
    c8.alignment = Alignment(horizontal="right"); c8.font = Font(bold=True, color="7C2D12"); c8.fill = PatternFill("solid", fgColor="FFF7ED")
    w.row_dimensions[rr].height = 21
rl = 5 + len(LOG)
c7 = w.cell(rl, 7, "Итого логистика"); c8 = w.cell(rl, 8, round(tot_log))
for cc in (c7, c8):
    cc.fill = PatternFill("solid", fgColor="7C2D12"); cc.font = Font(bold=True, color="FFFFFF"); cc.border = bd
c8.number_format = RUB; c8.alignment = Alignment(horizontal="right")

# авансы подразделений (колонки J/K = 10/11)
tot_adv = 0
for i, b in enumerate(sorted(ADV, key=lambda b: -ADV[b])):
    amt = round(ADV[b]); tot_adv += amt; rr = 5 + i
    c10 = w.cell(rr, 10, b); c10.border = bd; c10.font = Font(bold=True, color="1E3A8A")
    if i % 2: c10.fill = ALT
    c11 = w.cell(rr, 11, amt); c11.border = bd; c11.number_format = RUB
    c11.alignment = Alignment(horizontal="right"); c11.font = Font(bold=True, color="1E3A8A"); c11.fill = PatternFill("solid", fgColor="EFF6FF")
    w.row_dimensions[rr].height = 21
rv = 5 + len(ADV)
c10 = w.cell(rv, 10, "Итого авансы"); c11 = w.cell(rv, 11, round(tot_adv))
for cc in (c10, c11):
    cc.fill = PatternFill("solid", fgColor="1D4ED8"); cc.font = Font(bold=True, color="FFFFFF"); cc.border = bd
c11.number_format = RUB; c11.alignment = Alignment(horizontal="right")

# активные (колонки A/B)
tot_a = 0
for i, b in enumerate(sorted(xl, key=lambda b: -xl.get(b, 0))):
    debt = round(xl.get(b, 0)); tot_a += debt; rr = 5 + i
    c1 = w.cell(rr, 1, b); c1.border = bd; c1.font = Font(bold=True, color=G_TXT)
    if i % 2: c1.fill = ALT
    c2 = w.cell(rr, 2, debt); c2.border = bd; c2.number_format = RUB
    c2.alignment = Alignment(horizontal="right"); c2.font = Font(bold=True, color=G_TXT); c2.fill = HLF
    w.row_dimensions[rr].height = 21
ra = 5 + len(xl)
c1 = w.cell(ra, 1, "Итого активные"); c2 = w.cell(ra, 2, round(tot_a))
for cc in (c1, c2):
    cc.fill = PatternFill("solid", fgColor=G_HEAD); cc.font = Font(bold=True, color="FFFFFF"); cc.border = bd
c2.number_format = RUB; c2.alignment = Alignment(horizontal="right")

# старые долги (колонки D/E)
tot_o = 0
for i, b in enumerate(sorted(OLD, key=lambda b: -OLD[b])):
    debt = round(OLD[b]); tot_o += debt; rr = 5 + i
    c4 = w.cell(rr, 4, b); c4.border = bd; c4.font = Font(bold=True, color="92400E")
    if i % 2: c4.fill = ALT
    c5 = w.cell(rr, 5, debt); c5.border = bd; c5.number_format = RUB
    c5.alignment = Alignment(horizontal="right"); c5.font = Font(bold=True, color="92400E"); c5.fill = PatternFill("solid", fgColor="FEF9E7")
    w.row_dimensions[rr].height = 21
ro = 5 + len(OLD)
c4 = w.cell(ro, 4, "Итого сомнительная"); c5 = w.cell(ro, 5, round(tot_o))
for cc in (c4, c5):
    cc.fill = PatternFill("solid", fgColor="92400E"); cc.font = Font(bold=True, color="FFFFFF"); cc.border = bd
c5.number_format = RUB; c5.alignment = Alignment(horizontal="right")

# ВСЕГО (активные + старые)
rg = max(ra, ro, rl) + 2
w.merge_cells(start_row=rg, start_column=1, end_row=rg, end_column=7)
cg = w.cell(rg, 1, "ВСЕГО ДЕБИТОРКА (долги + сомнительная + логистика)")
cv = w.cell(rg, 8, round(tot_a + tot_o + tot_log))
for cc in [w.cell(rg, j) for j in range(1, 9)]:
    cc.fill = PatternFill("solid", fgColor=G_DARK); cc.border = bd
cg.font = Font(bold=True, color="FFFFFF", size=12); cg.alignment = Alignment(horizontal="left", vertical="center")
cv.font = Font(bold=True, color="FFFFFF", size=12); cv.number_format = RUB; cv.alignment = Alignment(horizontal="right")
w.row_dimensions[rg].height = 28

# ОБЩАЯ СУММА = дебиторка (долги + сомнительная + логистика) + авансы подразделений
rs = rg + 1
w.merge_cells(start_row=rs, start_column=1, end_row=rs, end_column=10)
cs = w.cell(rs, 1, "ОБЩАЯ СУММА (дебиторка + авансы подразделений)")
cu = w.cell(rs, 11, round(tot_a + tot_o + tot_log + tot_adv))
for cc in [w.cell(rs, j) for j in range(1, 12)]:
    cc.fill = PatternFill("solid", fgColor="111827"); cc.border = bd
cs.font = Font(bold=True, color="FFFFFF", size=13); cs.alignment = Alignment(horizontal="left", vertical="center")
cu.font = Font(bold=True, color="FFFFFF", size=13); cu.number_format = RUB; cu.alignment = Alignment(horizontal="right")
w.row_dimensions[rs].height = 30

for col, wd in zip("ABCDEFGHIJK", [24, 18, 3, 26, 16, 3, 26, 16, 3, 22, 16]): w.column_dimensions[col].width = wd
w.freeze_panes = "A5"

# Статус оплаты по назначению платежа: отгрузка оплачена, если её дата ≤ «оплачено до» из выписки
paidstat = {}
for (pd, b) in grp:
    if b not in xl: continue
    g = grp[(pd, b)]; ptd = paid_through.get(b)
    if ptd and g["dmin"] <= ptd:
        paidstat[(pd, b)] = "оплачено"
    else:
        paidstat[(pd, b)] = "просрочено" if pd <= TODAY else "ожидается"
STCOL = {"оплачено": "15803D", "частично": "B45309", "просрочено": "DC2626", "ожидается": "9CA3AF"}

# Закрываем «излишек»: если датированных неоплаченных отгрузок больше долга — гасим старые (они оплачены)
adj_amt = {}
for b in xl:
    batches = sorted([(pd, grp[(pd, b)]) for (pd, bb) in grp if bb == b and paidstat.get((pd, b)) != "оплачено"],
                     key=lambda x: x[1]["dmin"])
    excess = max(0.0, sum(g["amt"] for _, g in batches) - xl.get(b, 0))
    for pd, g in batches:
        if excess >= g["amt"] - 0.5:
            excess -= g["amt"]; adj_amt[(pd, b)] = 0.0          # полностью оплачена
        elif excess > 0:
            adj_amt[(pd, b)] = g["amt"] - excess; excess = 0.0  # частично оплачена
        else:
            adj_amt[(pd, b)] = g["amt"]

# Лист 2 — График оплат: все отгрузки по датам (брутто), только покупатели реестра
w2 = out.create_sheet("График оплат")
banner(w2, "ГРАФИК ОПЛАТ", 6, "неоплаченные отгрузки + входящий остаток · итог = долг по сверке")
headrow(w2, ["Период отгрузок", "Покупатель", "Наименование сырья", "Сумма к оплате", "Дата оплаты (план)", "Статус"], lefts={1, 2, 3, 6})
r = 5; i = 0; tot = 0; unpaid_b = defaultdict(float)
for (pd, b) in sorted(grp, key=lambda k: (grp[k]["dmin"], k[1])):   # по возрастанию даты отгрузки
    if b not in xl: continue   # только покупатели из реестра/сверки
    status = paidstat[(pd, b)]
    if status == "оплачено": continue   # показываем только неоплаченные
    amt = adj_amt.get((pd, b), grp[(pd, b)]["amt"])
    if amt <= 0.5: continue              # закрыта (оплачена «излишком»)
    g = grp[(pd, b)]
    dd = (datetime.date(*map(int, pd.split("-"))) - datetime.date(*map(int, TODAY.split("-")))).days
    status_txt = f"просрочено {-dd} дн" if dd < 0 else (f"через {dd} дн" if dd > 0 else "сегодня")
    status_color = "DC2626" if dd < 0 else ("166534" if dd == 0 else "9CA3AF")
    per = ddmm(g["dmin"]) + ("" if g["dmin"] == g["dmax"] else "–" + ddmm(g["dmax"]))
    tot += amt; unpaid_b[b] += amt
    for j, val in enumerate([per, b, ", ".join(g["frs"]), round(amt), ru(pd), status_txt], 1):
        cell = w2.cell(r, j, val); cell.border = bd
        if i % 2: cell.fill = ALT
        if j == 2: cell.font = Font(bold=True, color=G_TXT)
        if j == 4: cell.number_format = RUB; cell.alignment = Alignment(horizontal="right"); cell.font = Font(bold=True, color=G_TXT)
        if j == 5: cell.alignment = Alignment(horizontal="center")
        if j == 6: cell.font = Font(bold=True, color=status_color)
    w2.row_dimensions[r].height = 18; i += 1; r += 1
# Входящий остаток: долг − неоплаченные датированные отгрузки. Где нашёл дату акта в реестре — проставляем её.
OST_DATE = {"Техинвест": "2026-05-26", "Рустара": "2026-04-21", "Гофратара": "2026-06-17",
            "Россош Экопласт": "2026-06-23"}  # реализация РЭП по сч.167 от 23.06 (веду одной суммой)
            # ББФ убран: ФИФО закрывает старые по сумме, остаток → 0, отдельная строка не нужна
for b in sorted(xl, key=lambda b: -xl.get(b, 0)):
    adj = round(xl.get(b, 0) - unpaid_b.get(b, 0))
    if adj == 0: continue
    tot += adj
    od = OST_DATE.get(b)
    if od:
        pdo = paydate(od, b)
        dd = (datetime.date(*map(int, pdo.split("-"))) - datetime.date(*map(int, TODAY.split("-")))).days
        st = f"просрочено {-dd} дн" if dd < 0 else (f"через {dd} дн" if dd > 0 else "сегодня")
        row_vals = [ddmm(od), b, "остаток (акт " + ru(od) + ")", adj, ru(pdo), st]
        scolor = "DC2626" if dd < 0 else "9CA3AF"
    else:
        row_vals = ["до 03.05", b, "входящий остаток (без даты)", adj, "—", "без срока"]
        scolor = "9CA3AF"
    for j, val in enumerate(row_vals, 1):
        cell = w2.cell(r, j, val); cell.border = bd
        if i % 2: cell.fill = ALT
        if j == 2: cell.font = Font(bold=True, color=G_TXT)
        if j == 3: cell.font = Font(italic=True, color="6B7280")
        if j == 4: cell.number_format = RUB; cell.alignment = Alignment(horizontal="right"); cell.font = Font(bold=True, color="92400E" if adj < 0 else G_TXT)
        if j == 5: cell.alignment = Alignment(horizontal="center"); cell.font = Font(color="6B7280")
        if j == 6: cell.alignment = Alignment(horizontal="center"); cell.font = Font(bold=True, color=scolor)
    w2.row_dimensions[r].height = 18; i += 1; r += 1
# ИТОГО основного графика (активные: датированные неоплаченные + входящий остаток)
main_tot = tot
for j, val in enumerate(["", "", "ИТОГО (активные)", round(main_tot), "", ""], 1):
    cell = w2.cell(r, j, val); cell.fill = PatternFill("solid", fgColor=G_DARK); cell.font = Font(bold=True, color="FFFFFF"); cell.border = bd
    if j == 4: cell.number_format = RUB; cell.alignment = Alignment(horizontal="right")
w2.row_dimensions[r].height = 22

# Старый долг — отдельным столбиком справа (H/I)
for c, txt, left in [(8, "Сомнительная задолженность", True), (9, "Долг", False)]:
    h = w2.cell(4, c, txt); h.font = Font(bold=True, color="FFFFFF", size=10.5)
    h.fill = PatternFill("solid", fgColor="92400E"); h.border = bd
    h.alignment = Alignment(horizontal="left" if left else "center", vertical="center", wrap_text=True)
tot_o = 0
for i2, b in enumerate(sorted(OLD, key=lambda b: -OLD[b])):
    amt = round(OLD[b]); tot_o += amt; rr = 5 + i2
    c8 = w2.cell(rr, 8, b); c8.border = bd; c8.font = Font(bold=True, color="92400E")
    if i2 % 2: c8.fill = ALT
    c9 = w2.cell(rr, 9, amt); c9.border = bd; c9.number_format = RUB
    c9.alignment = Alignment(horizontal="right"); c9.font = Font(bold=True, color="92400E"); c9.fill = PatternFill("solid", fgColor="FEF9E7")
    w2.row_dimensions[rr].height = 18
rr = 5 + len(OLD)
c8 = w2.cell(rr, 8, "Итого сомнит."); c9 = w2.cell(rr, 9, round(tot_o))
for cc in (c8, c9):
    cc.fill = PatternFill("solid", fgColor="92400E"); cc.font = Font(bold=True, color="FFFFFF"); cc.border = bd
c9.number_format = RUB; c9.alignment = Alignment(horizontal="right")
c8 = w2.cell(rr + 1, 8, "ВСЕГО"); c9 = w2.cell(rr + 1, 9, round(main_tot + tot_o))
for cc in (c8, c9):
    cc.fill = PatternFill("solid", fgColor=G_DARK); cc.font = Font(bold=True, color="FFFFFF", size=11); cc.border = bd
c9.number_format = RUB; c9.alignment = Alignment(horizontal="right")

# --- СВОДКА внизу 2-го листа: движение за день = предоставленные данные (MOV_SHIP/MOV_PAY) ---
# Сводка отвязана от накопленного долга: только движение за рабочие дни 18–19.06
ship_today = {"ББФ": 511582, "Промсталь": 222950}                                   # отгрузки 13.07 (Комоза/Технопарк/ГлобалТрейд/Максим/Экобрянск → ББФ; Орион полигон + банка жесть → Промсталь)
paid_today = {"ДПЛ Полимер": 183136, "Энерго-Сити": 70000}                          # оплаты 14.07: ДПЛ сч.182 (закрыт в 0); Энерго-Сити 70 000 плёнка стрейч (новый, предоплата — отгрузки ещё нет)
frac_today = defaultdict(list)
for s in ships:                              # сырьё по покупателям из новых актов
    if s["buyer"] in ship_today and s["date"] >= "2026-07-03":
        if s["fr"] not in frac_today[s["buyer"]]: frac_today[s["buyer"]].append(s["fr"])
# приглушённая палитра для сводки (менее броско)
SVH = "94A3B8"; SVC = "CBD5E1"; SVT = "475569"; SVF = "F1F5F9"
def sv_head(rr, title):
    w2.merge_cells(start_row=rr, start_column=1, end_row=rr, end_column=6)
    for j in range(1, 7): w2.cell(rr, j).fill = PatternFill("solid", fgColor=SVH)
    c = w2.cell(rr, 1, title); c.font = Font(bold=True, color="FFFFFF", size=11.5)
    c.alignment = Alignment(horizontal="left", vertical="center"); w2.row_dimensions[rr].height = 22
def sv_cols(rr, cols):
    for txt, col, left in cols:
        cell = w2.cell(rr, col, txt); cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor=SVC)
        cell.border = bd; cell.alignment = Alignment(horizontal="left" if left else "right")
def sv_total(rr, label, total):
    a = w2.cell(rr, 1, label); v = w2.cell(rr, 6, round(total))
    for cc in (a, v): cc.fill = PatternFill("solid", fgColor=SVH); cc.font = Font(bold=True, color="FFFFFF"); cc.border = bd
    v.number_format = RUB; v.alignment = Alignment(horizontal="right")
DL = "14.07.2026"                             # сводка — за предыдущий рабочий день (14.07)
rs = r + 2
# Блок 1 — отгрузки за дату
sv_head(rs, f"ОТГРУЗКИ ЗА {DL}"); rs += 1
sv_cols(rs, [("Покупатель", 1, True), ("Сырьё", 3, True), ("Сумма отгрузки", 6, False)]); rs += 1
tship = 0
for i2, b in enumerate(sorted(ship_today, key=lambda x: -ship_today[x])):
    if ship_today[b] <= 0: continue
    amt = round(ship_today[b]); tship += amt
    a = w2.cell(rs, 1, b); a.border = bd; a.font = Font(bold=True, color=SVT)
    c = w2.cell(rs, 3, ", ".join(frac_today.get(b, []))); c.border = bd; c.font = Font(color=SVT, size=9)
    v = w2.cell(rs, 6, amt); v.border = bd; v.number_format = RUB; v.alignment = Alignment(horizontal="right"); v.font = Font(bold=True, color=SVT)
    if i2 % 2:
        for j in (1, 3, 6): w2.cell(rs, j).fill = PatternFill("solid", fgColor=SVF)
    rs += 1
if tship == 0:
    w2.cell(rs, 1, "— отгрузок не было").font = Font(italic=True, color="9CA3AF"); rs += 1
sv_total(rs, "ИТОГО отгружено", tship); rs += 3
# Блок 2 — поступления за дату отчёта (та же логика, что отгрузки)
sv_head(rs, f"ПОСТУПЛЕНИЯ ЗА {DL}"); rs += 1
sv_cols(rs, [("Покупатель", 1, True), ("Сумма поступления", 6, False)]); rs += 1
tpay = 0
for i2, b in enumerate(sorted(paid_today, key=lambda x: -paid_today[x])):
    if paid_today[b] <= 0: continue
    amt = round(paid_today[b]); tpay += amt
    a = w2.cell(rs, 1, b); a.border = bd; a.font = Font(bold=True, color=SVT)
    v = w2.cell(rs, 6, amt); v.border = bd; v.number_format = RUB; v.alignment = Alignment(horizontal="right"); v.font = Font(bold=True, color=SVT)
    if i2 % 2:
        for j in (1, 6): w2.cell(rs, j).fill = PatternFill("solid", fgColor=SVF)
    rs += 1
if tpay == 0:
    w2.cell(rs, 1, "— поступлений не было").font = Font(italic=True, color="9CA3AF"); rs += 1
sv_total(rs, "ИТОГО поступления", tpay); rs += 3
# Блок 3 — изменения авансов за дату отчёта: было → стало → разница
sv_head(rs, f"ИЗМЕНЕНИЯ АВАНСОВ ЗА {DL}"); rs += 1
for txt, col, left in [("Подразделение", 1, True), ("Было", 3, False), ("Стало", 4, False), ("Разница", 6, False)]:
    cell = w2.cell(rs, col, txt); cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor=SVC)
    cell.border = bd; cell.alignment = Alignment(horizontal="left" if left else "right")
rs += 1; tdiff = 0
for i2, (b, (was, now)) in enumerate(sorted(ADV_CHANGES.items(), key=lambda x: -(x[1][1] - x[1][0]))):
    diff = round(now - was); tdiff += diff
    a = w2.cell(rs, 1, b); a.border = bd; a.font = Font(bold=True, color=SVT)
    for col, val in [(3, round(was)), (4, round(now))]:
        c = w2.cell(rs, col, val); c.border = bd; c.number_format = RUB; c.alignment = Alignment(horizontal="right"); c.font = Font(color=SVT)
    dv = w2.cell(rs, 6, diff); dv.border = bd; dv.number_format = '+#,##0" ₽";-#,##0" ₽"'
    dv.alignment = Alignment(horizontal="right"); dv.font = Font(bold=True, color="15803D" if diff >= 0 else "B91C1C")
    if i2 % 2:
        for j in (1, 3, 4, 6): w2.cell(rs, j).fill = PatternFill("solid", fgColor=SVF)
    rs += 1
if not ADV_CHANGES:
    w2.cell(rs, 1, "— изменений не было").font = Font(italic=True, color="9CA3AF"); rs += 1
a = w2.cell(rs, 1, "ИТОГО разница"); v = w2.cell(rs, 6, round(tdiff))
for cc in (a, v): cc.fill = PatternFill("solid", fgColor=SVH); cc.font = Font(bold=True, color="FFFFFF"); cc.border = bd
v.number_format = '+#,##0" ₽";-#,##0" ₽"'; v.alignment = Alignment(horizontal="right")

for col, wd in zip("ABCDEF", [15, 16, 24, 16, 16, 17]): w2.column_dimensions[col].width = wd
for col, wd in zip("GHI", [3, 22, 14]): w2.column_dimensions[col].width = wd
w2.freeze_panes = "A5"

# Лист 3 — Авансы подразделений
ADV = {"Кравцова": 1893747, "Шоссейная": 4704857, "Клинцы": 0, "Бурова (Орёл)": 597785}   # суммы авансов
w4 = out.create_sheet("Авансы подразделений")
banner(w4, "АВАНСЫ ПОДРАЗДЕЛЕНИЙ", 4, "выданные авансы по подразделениям")
hcell4 = lambda c, txt, left: (lambda cell: (
    setattr(cell, "font", Font(bold=True, color="FFFFFF", size=10.5)),
    setattr(cell, "fill", PatternFill("solid", fgColor=G_HEAD)),
    setattr(cell, "border", bd),
    setattr(cell, "alignment", Alignment(horizontal="left" if left else "center", vertical="center"))))(w4.cell(4, c, txt))
hcell4(1, "Подразделение", True); hcell4(2, "Аванс", False)
w4.row_dimensions[4].height = 26
r = 5; tot = 0
for i2, b in enumerate(ADV):
    amt = round(ADV[b]); tot += amt
    c1 = w4.cell(r, 1, b); c1.border = bd; c1.font = Font(bold=True, color=G_TXT)
    if i2 % 2: c1.fill = ALT
    c2 = w4.cell(r, 2, amt); c2.border = bd; c2.number_format = RUB
    c2.alignment = Alignment(horizontal="right"); c2.font = Font(bold=True, color=G_TXT); c2.fill = HLF
    w4.row_dimensions[r].height = 22; r += 1
c1 = w4.cell(r, 1, "ИТОГО"); c2 = w4.cell(r, 2, round(tot))
for cc in (c1, c2):
    cc.fill = PatternFill("solid", fgColor=G_DARK); cc.font = Font(bold=True, color="FFFFFF", size=11); cc.border = bd
c2.number_format = RUB; c2.alignment = Alignment(horizontal="right")
w4.row_dimensions[r].height = 24
w4.column_dimensions["A"].width = 22; w4.column_dimensions["B"].width = 18
w4.freeze_panes = "A5"

out.save(OUT)

# копия в папку «Ежедневные отчёты за <месяц>» на рабочем столе
import shutil
MNOM=["","январь","февраль","март","апрель","май","июнь","июль","август","сентябрь","октябрь","ноябрь","декабрь"]
DAILY_DIR = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[int(TODAY.split('-')[1])]}")
os.makedirs(DAILY_DIR, exist_ok=True)
shutil.copy2(OUT, os.path.join(DAILY_DIR, os.path.basename(OUT)))

# дата файла = дате отчёта (для сортировки папки по дате)
_cyc_ts = __import__("time").mktime((int(TODAY[:4]),int(TODAY[5:7]),int(TODAY[8:10]),12,0,0,0,0,-1))
os.utime(os.path.join(DAILY_DIR, os.path.basename(OUT)), (_cyc_ts,_cyc_ts))

# --- выгрузка JSON для приложения: вкладка «Отчёт по покупателям» подтягивает долги отсюда ---
report_json = {
    "date": TODAY, "dateRu": ru(TODAY), "svodkaLabel": DL,
    "active":    [{"buyer": b, "debt": round(v)} for b, v in sorted(xl.items(),   key=lambda x: -x[1])],
    "doubtful":  [{"buyer": b, "debt": round(v)} for b, v in sorted(OLD.items(),  key=lambda x: -x[1])],
    "logistics": [{"name": b,  "debt": round(v)} for b, v in sorted(LOG.items(),  key=lambda x: -x[1])],
    "advances":  [{"unit": b,  "amount": round(v)} for b, v in sorted(ADV.items(), key=lambda x: -x[1])],
    "shipToday": [{"buyer": b, "amount": round(v)} for b, v in sorted(ship_today.items(), key=lambda x: -x[1]) if v > 0],
    "payToday":  [{"buyer": b, "amount": round(v)} for b, v in sorted(paid_today.items(), key=lambda x: -x[1]) if v > 0],
    "totals": {
        "active": round(sum(xl.values())), "doubtful": round(sum(OLD.values())),
        "logistics": round(sum(LOG.values())), "advances": round(sum(ADV.values())),
        "receivables": round(sum(xl.values()) + sum(OLD.values()) + sum(LOG.values())),
        "grand": round(sum(xl.values()) + sum(OLD.values()) + sum(LOG.values()) + sum(ADV.values())),
    },
}
os.makedirs("public", exist_ok=True)
with open("public/daily-report.json", "w", encoding="utf-8") as _f:
    json.dump(report_json, _f, ensure_ascii=False, indent=2)

print("OK:", os.path.basename(OUT), "| листы:", out.sheetnames, "| долг:", round(sum(xl.values())))
print("копия ->", DAILY_DIR)
