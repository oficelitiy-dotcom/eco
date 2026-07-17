#!/usr/bin/env python3
"""Отчёт по ВКЛ: сколько взяли, на кого, под какую отгрузку, когда заплатит завод
и закрыли ли мы этим поступлением линию.

Источники:
  ВКЛ.xlsx (оцифровка рукописного журнала)     — транши и поставщики
  выписки Уралсиба …4167 / …9004168            — выдачи, гашения, проценты, приходы заводов
  Покупатели-поставщики.xlsx                   — сроки оплаты и что принимает завод
"""
import openpyxl, os, re, glob, datetime
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

home = os.path.expanduser("~")
SRC = home + "/Downloads/Telegram Desktop/ВКЛ.xlsx"
BUYERS_REF = home + "/Downloads/Покупатели-поставщики.xlsx"
AS_OF = "2026-07-16"
_d = AS_OF[8:] + "." + AS_OF[5:7] + "." + AS_OF[:4]
OUT = home + f"/Downloads/Отчёт по ВКЛ — {_d}.xlsx"

VKL_LIMIT = 15_000_000
OUR_ACC = {"40702810602350004167", "40702810602359004168"}
BUYER_INN = {"3254005978": "ББФ", "4825047455": "Л-Пак", "5720023917": "ОМП", "9728061252": "Рустара",
             "7751276020": "Промсталь"}

# Промстали нет в справочнике «Покупатели-поставщики.xlsx», хотя это крупнейший покупатель.
# Срок 27 кал. дней и оплата по средам, цена на полигон 12,25 ₽/кг — заказчик, 17.07.2026.
# (В Договор_ПРОМСТАЛЬ.docx п. 2.2 написано 21 день — договор устарел, идём по факту.)
REF_EXTRA = {"Промсталь": (27, "кал.дней", "тюк картон")}

# Заводы, которые платят реестром по одному дню недели: 0=пн … 6=вс.
# Промсталь: реестр в среду, деньги приходят до четверга (заказчик, 17.07.2026) — берём четверг.
# Выписки это подтверждают: из 20 дат 11 четвергов и 6 сред.
PAYDAY = {"Промсталь": 3}

# --- рукописный журнал: дата отгрузки + пометка «кому» (заказчик, 16.07.2026) ---
# «картон» = ББФ, «л-пак» = Л-Пак, «биг-бег» = Рустара
SHIP = {
    # Агроторг (1 500 000 от 05.06 и 508 820 от 16.06) — закрытие старого долга, а не закупка
    # (заказчик, 17.07.2026). Отгрузки были раньше, за них завод уже рассчитался, поэтому
    # своего поступления у этих денег нет — см. NOT_SHIPMENT. В отчётах Транзита за июнь-июль
    # отгрузок Агроторга действительно ноль, что это и подтверждает.
    ("2026-06-05", "сергей тула"):       ("04.06.2026",       "картон (л-пак)"),
    ("2026-06-16", "максим гофра"):      ("04.06.2026",       "картон"),
    ("2026-06-16", "дина орёл"):         ("04.06.2026",       "ББФ картон"),
    # в рукописи цифра нечёткая; 08.06 подтверждено заказчиком 16.07.2026 и сходится
    # со счётом №155 от 08.06 (Л-Пак заплатил 162 240 ₽ 15.06)
    ("2026-06-16", "сергей тула"):       ("08.06.2026",       "л-пак"),
    ("2026-06-16", "цессор"):            ("03.06.2026",       "картон"),
    # «Глобал» = «ГлобалТрейд» — один поставщик сырья (заказчик, 17.07.2026): 85 отгрузок
    # за июнь-июль возит картон, плёнку и пп-ящик по 2-5 т в день на Экобрянск, Базу Кравцова и ББФ.
    # Экобрянск и ББФ — одно направление (заказчик, 17.07.2026; так же в build_tonnage_xlsx.py).
    # Под снятие 16.06 есть отгрузки ровно 16.06 на Экобрянск.
    ("2026-06-16", "глобал"):            ("16.06.2026",       "картон"),
    ("2026-06-16", "глобал трейд"):      ("16.06.2026",       "картон"),
    # отгрузка 10.06 — заказчик, 16.07.2026; завода в рукописи нет, но приход ББФ 08.07
    # идёт за период 05.06–11.06 и до этого ни к чему не привязывался
    ("2026-06-16", "сергей новозыбков"): ("10.06.2026",       "картон"),
    # отгрузка 03.07 — заказчик, 16.07.2026. Завод в рукописи не указан; поставлен ББФ
    # по аналогии с прочим картоном, банком не подтверждается (03.07 ни в один период ещё не попал)
    ("2026-06-16", "сергей стародуб"):   ("03.07.2026",       "картон"),
    ("2026-06-18", "арион"):             ("18.06.2026",       "картон"),
    # Коломна = Коломенский МПК, отгружает на Промсталь (заказчик, 17.07.2026).
    # Рейсов девять (24.06–15.07); под транш 18.06 берём первый после снятия — 24.06.
    ("2026-06-18", "коломна"):           ("24.06.2026",       "промсталь"),
    ("2026-06-18", "тарас"):             ("17.06.2026",       "картон"),
    # Гофра = «Максим Гофротара», возит тюк картон на ББФ (Отчет Транзит за июнь 2026.xlsx).
    # Под снятие 18.06 есть отгрузка ровно 18.06 на 137 804 ₽.
    ("2026-06-18", "гофра"):             ("18.06.2026",       "картон"),
    ("2026-06-18", "владимир людиново"): ("18.06.2026",       "картон"),
    # отгрузка 19.06 — заказчик, 16.07.2026. Завод в рукописи не указан; ББФ по аналогии
    # с прочим картоном — приход ББФ 15.07 идёт за 15.06–18.06 и 19.06 в него не попадает
    ("2026-06-19", "унеча"):             ("19.06.2026",       "картон"),
    ("2026-06-29", "тарас"):             ("26.06.2026",       "картон"),
    ("2026-06-29", "лот"):               ("",                 "картон"),
    # Сергиево-Посадский МПК → Промсталь (заказчик, 17.07.2026): пять рейсов 01.07–14.07
    # на 358 195 ₽ закупки при 355 000 с ВКЛ. Берём первый рейс после снятия — 01.07.
    # Закупка у полигона 3,55 ₽/кг, продажа Промстали 12,25 — отсюда большая маржа.
    ("2026-06-29", "сергиев посад"):     ("01.07.2026",       "промсталь"),
    ("2026-06-29", "дина"):              ("27.06–28.06.2026", "картон"),
    ("2026-07-03", "тарас"):             ("03.07.2026",       "картон"),
    ("2026-07-03", "валера"):            ("02.07.2026",       "картон"),
    ("2026-07-03", "орион"):             ("28.06.2026",       "картон"),
    ("2026-07-03", "ип исаев"):          ("30.06.2026",       "биг-бег"),
    ("2026-07-06", "дина орёл"):         ("03.07–06.07.2026", "картон"),
    ("2026-07-06", "тарас"):             ("03.07.2026",       "картон"),
    # под транш 06.07 — первый рейс Коломны после снятия, 10.07
    ("2026-07-06", "лот коломна"):       ("10.07.2026",       "промсталь"),
}
RENAME = {
    ("2026-06-29", "лот"): "Сергиев Посад",   # в рукописи «С. Посад» (заказчик, 16.07.2026)
    ("2026-06-16", "штрафы"): "Штрафы авто",  # А.С., штрафы за автомобили (заказчик, 16.07.2026)
}

# Проверено с заказчиком — это НЕ сырьё, отгрузки под этими деньгами нет.
NOT_SHIPMENT = {"альянск эко"}

# Почему у расхода не будет своего поступления — подпись в колонку «Чем закрывать».
WHY = {
    "агроторг": "закрытие старого долга — поступления не будет",
    "агроторг брянск": "закрытие старого долга — поступления не будет",
}

# Снятия 08–14.07: в ВКЛ.xlsx их нет — данные из таблицы и рукописи (фото 16.07.2026, 21:01).
# Сумма транша — выдача по банку. Строка: (поставщик, сумма, отгрузка, пометка, подразделение, коммент)
EXTRA = [
    ("2026-07-08", 1_059_000, [
        ("Николай Ивановский", 596_305, "", "", "Менеджер Брянск", ""),
        ("Тарас", 232_800, "07.07.2026", "картон", "Транзит", ""),
        ("Сергей Тула", 221_200, "06.07.2026", "картон", "Транзит",
         "в рукописи 396 200, из них 175 000 дал Саша"),
    ]),
    ("2026-07-09", 100_000, [
        ("Комоза", 126_200, "01.07.2026", "картон", "Транзит", ""),
    ]),
    ("2026-07-10", 223_000, [
        # в таблице «Зелёный город», в рукописи «Тарас» — один контрагент (заказчик, 16.07.2026)
        ("Тарас", 222_500, "09.07.2026", "картон", "Транзит", ""),
    ]),
    ("2026-07-14", 827_200, [
        ("Цессор", 153_900, "30.06.2026", "картон", "Транзит", ""),
        ("ЛОТ Сергеев", 510_000, "", "", "Транзит", "отгрузки будут с 18.07"),
        ("лот можайск", 162_000, "", "", "Транзит", "отгрузки будут с 18.07"),
    ]),
]
# Одна строка журнала на деле распадается надвое (заказчик, 16.07.2026).
# 19.06 по А.С. взяли 500 000, из них 175 000 Саша отдал Сергею Туле на отгрузку 06.07 —
# в рукописи за 08.07 это и подписано: «396 200, из них 175 000 дал Саша» (221 200 + 175 000).
# Ключ: (дата транша, поставщик, сумма) → [(сумма, имя, отгрузка, пометка, подразделение, коммент)]
SPLIT = {
    ("2026-06-19", "(не указан)", 500_000): [
        (175_000, "Сергей Тула", "06.07.2026", "картон", "Транзит",
         "через Сашу, из 500 000 по А.С. от 19.06"),
        (325_000, "(не указан)", "", "", "А.С.", ""),
    ],
}
DEPT_KEYS = {"транзит", "менеджер брянск", "логистика", "а.с.", "иные расходы"}
DEPT_CANON = {k: k.title().replace("А.С.", "А.С.") for k in DEPT_KEYS}
DEPT_CANON.update({"а.с.": "А.С.", "менеджер брянск": "Менеджер Брянск", "транзит": "Транзит",
                   "логистика": "Логистика", "иные расходы": "Иные расходы"})


def buyer_of(mark):
    m = mark.lower()
    if "промсталь" in m:
        return "Промсталь"
    if "л-пак" in m or "лпак" in m:
        return "Л-Пак"
    if "биг" in m:
        return "Рустара"
    if "ббф" in m or "картон" in m:
        return "ББФ"
    return ""


def buyer_by_goods(goods):
    """Завод по товару для блока отгрузок Менеджера Брянск (заказчик, 16.07.2026):
    тюк картон → ББФ, биг бег → Рустара, стрейч и ПВД → ОМП.
    Порядок важен: «тюк биг бег 4» — это биг-бег, а не картон."""
    g = (goods or "").lower()
    if "биг бег" in g:
        return "Рустара"
    if "пвд" in g or "стрейч" in g:
        return "ОМП"
    if "картон" in g:
        return "ББФ"
    return ""


def load_ref():
    """{'ББФ': (27, 'кал.дней', 'картон')} — срок оплаты и что принимает завод.
    Хардкод в add_payment_cols.py / build_formirovanie_transit.py устарел, берём справочник."""
    ws = openpyxl.load_workbook(BUYERS_REF, data_only=True)["Покупатели"]
    ref = [(str(r[0]).strip().lower(), r[2], r[4], r[5]) for r in ws.iter_rows(values_only=True)
           if r and r[0] and str(r[0]).strip() != "Название компании"]
    out = dict(REF_EXTRA)   # Промсталь — из договора, в справочнике его нет
    for short in ("ББФ", "Л-Пак", "Рустара", "ОМП"):
        # startswith, а не «in»: «омп» есть внутри «Сырьевая Самарская компАНИЯ»
        hit = next((x for x in ref if x[0].startswith(short.lower())), None)
        if not hit or not isinstance(hit[2], (int, float)):
            raise SystemExit(f"Нет срока оплаты для «{short}» в {BUYERS_REF}")
        out[short] = (int(hit[2]), str(hit[3] or "кал.дней").strip(), str(hit[1] or "").strip())
    return out


REF = load_ref()


def due_date(d, buyer):
    """«банк.дней» = рабочие дни (пн-пт); производственный календарь не учитываем.
    Для заводов из PAYDAY срок дотягиваем до их дня реестра — Промсталь платит по средам."""
    if not d or buyer not in REF:
        return None
    days, kind, _ = REF[buyer]
    if "банк" in kind:
        cur = d
        while days > 0:
            cur += datetime.timedelta(days=1)
            if cur.weekday() < 5:
                days -= 1
    else:
        cur = d + datetime.timedelta(days=days)
    wd = PAYDAY.get(buyer)
    if wd is not None:
        cur += datetime.timedelta(days=(wd - cur.weekday()) % 7)
    return cur


WD_RU = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]


def terms_label(b):
    days, kind, _ = REF[b]
    s = f"{days} {'банк.' if 'банк' in kind else 'кал.'} дн"
    if b in PAYDAY:
        s += f", платит по {WD_RU[PAYDAY[b]]}"
    return s


def raw_of(b):
    return REF[b][2] if b in REF else ""


def ship_date(s):
    """Для диапазона («27.06–28.06») берём последнюю дату — отсрочка идёт от конца отгрузки."""
    if not s:
        return None
    y = re.search(r"(\d{4})", s)
    dd = re.findall(r"(\d{2})\.(\d{2})", s)
    return datetime.date(int(y.group(1)), int(dd[-1][1]), int(dd[-1][0])) if (y and dd) else None


# --- выписки ---
def _f(t, k):
    m = re.search(rf"^{k}=(.*)$", t, re.M)
    return m.group(1).strip() if m else ""


def _amt(doc):
    for k in ("Сумма", "СуммаКт", "СуммаДт"):
        v = _f(doc, k)
        if v:
            try:
                return float(v)
            except ValueError:
                pass
    return None


def _dt(s):
    try:
        return datetime.datetime.strptime(s, "%d.%m.%Y").date()
    except ValueError:
        return None


def invoice_dates(purpose):
    """Даты счетов/УПД из назначения платежа.
    Л-Пак, Рустара и ОМП не пишут период отгрузок — только «счёт N от ДД.ММ.ГГГГ».
    Дата счёта совпадает с датой отгрузки (заказчик, 16.07.2026: счёт 188 от 06.07 = наш ПВД и стрейч),
    поэтому по ней и привязываем платёж к строке."""
    out = []
    for dd, mm, yy in re.findall(r"(\d{2})[./](\d{2})[./](\d{2,4})", purpose):
        y = int(yy) + 2000 if len(yy) == 2 else int(yy)
        try:
            out.append(datetime.date(y, int(mm), int(dd)))
        except ValueError:
            pass
    return out


def load_bank():
    """Имена файлов разные, документы дублируются между выгрузками — дедуплицируем."""
    files = [f for f in glob.glob(home + "/Downloads/*.txt")
             if re.search(r"0004167|9004168", os.path.basename(f))]
    docs = {}
    for f in files:
        raw = open(f, encoding="cp1251", errors="replace").read()
        for doc in raw.split("СекцияДокумент=")[1:]:
            a, d = _amt(doc), _dt(_f(doc, "Дата"))
            if a is not None and d:
                docs[(d, _f(doc, "Номер"), a, _f(doc, "ПлательщикСчет"), _f(doc, "ПолучательСчет"))] = doc
    vkl, inc = [], []
    for (d, _n, a, _s, rcv), doc in docs.items():
        p = _f(doc, "НазначениеПлатежа")
        if "GD1/00013" in doc:
            vkl.append({"date": d, "amount": a,
                        "kind": "выдача" if "Выдача кредита" in p else
                                "гашение" if "Гашение кредита" in p else "проценты"})
        if _f(doc, "ПлательщикИНН") in BUYER_INN and rcv in OUR_ACC:
            # ББФ пишет период отгрузок — по нему привязываем платёж к отгрузке.
            # Л-Пак / Рустара / ОМП пишут номер счёта, периода нет.
            m = re.search(r"ЗА ПЕРИОД С ([\d.]+)Г?\.?\s*ПО ([\d.]+)", p, re.I)
            inc.append({"date": d, "buyer": BUYER_INN[_f(doc, "ПлательщикИНН")], "amount": a,
                        "from": _dt(m.group(1).rstrip(".")) if m else None,
                        "to": _dt(m.group(2).rstrip(".")) if m else None,
                        "inv": invoice_dates(p), "purpose": p})
    return sorted(vkl, key=lambda x: (x["date"], x["amount"])), inc


# --- разбор ВКЛ.xlsx ---
ws_s = openpyxl.load_workbook(SRC, data_only=True)["Лист1"]
tranches, cur = [], None
for r in range(4, ws_s.max_row + 1):
    m, n = ws_s.cell(r, 13).value, ws_s.cell(r, 14).value
    o, p, q = (ws_s.cell(r, c).value for c in (15, 16, 17))
    if isinstance(m, (int, float)):
        cur = {"date": n.date(), "amount": float(m), "rows": []}
        tranches.append(cur)
    if isinstance(q, (int, float)) and cur:
        iso = cur["date"].isoformat()
        raw = (p or "").strip()
        dept = (o or "").strip()
        if not raw or (not dept and raw.lower() in DEPT_KEYS):
            if not dept and raw.lower() in DEPT_KEYS:
                dept = raw
            raw = "(не указан)"
        parts = SPLIT.get((iso, raw.lower(), int(q)))
        if parts:
            for amt, name, ship, mark, dp, note in parts:
                sd, b = ship_date(ship), buyer_of(mark)
                cur["rows"].append({"supplier": name, "amount": float(amt), "ship": ship, "buyer": b,
                                    "ship_date": sd, "due": due_date(sd, b), "taken": cur["date"],
                                    "dept": dp, "note": note})
            continue
        ship, mark = SHIP.get((iso, raw.lower()), ("", ""))
        b = buyer_of(mark)
        sd = ship_date(ship)
        cur["rows"].append({"supplier": RENAME.get((iso, raw.lower()), raw), "amount": float(q),
                            "ship": ship, "buyer": b, "ship_date": sd, "due": due_date(sd, b),
                            "taken": cur["date"], "dept": DEPT_CANON.get(dept.lower(), dept or "—"),
                            "note": ""})

# Блок отгрузок Менеджера Брянск — колонки C:J того же листа. Там всё расписано:
# дата, заготовитель, товар, вес, цена и когда мы рассчитались налом.
mb_ship = []
for r in range(4, 17):
    d, name = ws_s.cell(r, 3).value, ws_s.cell(r, 4).value
    w, price = ws_s.cell(r, 6).value, ws_s.cell(r, 7).value
    if not (name and isinstance(w, (int, float)) and isinstance(price, (int, float))):
        continue
    goods = (ws_s.cell(r, 5).value or "").strip()
    b = buyer_by_goods(goods)
    sd = d.date() if d else None
    nal = ws_s.cell(r, 10).value      # когда рассчитались с заготовителем — это и есть «когда взяли»
    mb_ship.append({"supplier": str(name).strip(), "amount": round(float(w) * float(price), 2),
                    "ship": sd.strftime("%d.%m.%Y") if sd else "", "ship_date": sd,
                    "goods": goods, "buyer": b, "due": due_date(sd, b),
                    "taken": nal.date() if nal else sd,
                    "weight": float(w), "price": float(price),
                    "dept": "Менеджер Брянск", "note": "", "src": "нал"})

for iso, amt, rows in EXTRA:
    d = datetime.date.fromisoformat(iso)
    t = {"date": d, "amount": float(amt), "rows": []}
    for name, s, ship, mark, dept, note in rows:
        sd, b = ship_date(ship), buyer_of(mark)
        t["rows"].append({"supplier": name, "amount": float(s), "ship": ship, "buyer": b,
                          "ship_date": sd, "due": due_date(sd, b), "taken": d,
                          "dept": dept, "note": note})
    tranches.append(t)
tranches.sort(key=lambda t: t["date"])

bank_vkl, bank_inc = load_bank()
took = sum(x["amount"] for x in bank_vkl if x["kind"] == "выдача")
repaid = sum(x["amount"] for x in bank_vkl if x["kind"] == "гашение")
paid_pct = sum(x["amount"] for x in bank_vkl if x["kind"] == "проценты")
debt = took - repaid
rows_all = [x for t in tranches for x in t["rows"]]

for x in rows_all + mb_ship:
    sd = x["ship_date"]
    # ББФ — по периоду отгрузок из назначения; остальные — по дате счёта (она же дата отгрузки)
    x["paid"] = next((i for i in bank_inc if i["buyer"] == x["buyer"] and sd
                      and ((i["from"] and i["from"] <= sd <= i["to"])
                           or (not i["from"] and sd in i["inv"] and i["date"] >= sd))), None)

rep_day = {}
for x in bank_vkl:
    if x["kind"] == "гашение":
        rep_day[x["date"]] = rep_day.get(x["date"], 0) + x["amount"]

# Гашение по позициям НЕ разносим. Единственное гашение (15.07, 700 000) сделано не из денег
# заводов: в тот же день пришли ровно 700 000 от ООО «НЕГАБАРИТ-ТРАНС» за ТЭУ (счёт 201 от 15.07)
# и сразу ушли на линию — это прокрутка ВКЛ (заказчик, 17.07.2026).
# Значит с поступлений заводов не закрыта ни одна отгрузка.
for x in rows_all + mb_ship:
    x["closed"] = 0

today = datetime.date.fromisoformat(AS_OF)
mb_total = sum(x["amount"] for x in mb_ship)

# Строки ВКЛ на заготовителей Менеджера Брянск — это оплата закупки, а не расход:
# сами отгрузки перечислены отдельно (блок C:J) и уже попали в таблицу под отгрузку.
# Держать их ещё и в расходах значит считать одни деньги дважды, поэтому убираем.
def is_zagotovitel(x):
    n = x["supplier"].lower()
    return any(n in z["supplier"].lower() for z in mb_ship)


under_ship = [x for x in rows_all if x["buyer"]]
mb_funding = [x for x in rows_all if not x["buyer"] and is_zagotovitel(x)]
expenses = [x for x in rows_all if not x["buyer"] and not is_zagotovitel(x)]
mb_funded = sum(x["amount"] for x in mb_funding)
exp_total = sum(x["amount"] for x in expenses)

# --- вывод ---
G, DK, LT = "166534", "14532D", "ECFDF5"
RED, BLUE, GREY, AMB = "B91C1C", "1D4ED8", "6B7280", "B45309"
RUB = '#,##0" ₽"'
thin = Side(style="thin", color="D1FAE5"); bd = Border(thin, thin, thin, thin)
NC = 10

wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Отчёт ВКЛ"
ws.sheet_view.showGridLines = False
for i, w in enumerate([28, 14, 13, 17, 26, 9, 15, 16, 12, 12], 1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w


def title(row, text, fill=G, size=16, h=34):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=NC)
    c = ws.cell(row, 1, text)
    c.font = Font(bold=True, size=size, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=fill)
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = h


def header(row, cols):
    for i, h in enumerate(cols, 1):
        c = ws.cell(row, i, h); c.font = Font(bold=True, size=9, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=DK); c.border = bd
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 26


title(1, "ОТЧЁТ ПО ВКЛ")
ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=NC)
c = ws.cell(2, 1, f"договор 0235-GD1/00013 от 21.05.2026 · Уралсиб · на {_d}")
c.font = Font(size=10, color=GREY); c.alignment = Alignment(horizontal="left", indent=1)

# Обе таблицы отгрузок — «на кого взяли» и «Менеджер Брянск» — рисуем одним кодом,
# чтобы колонки и смысл «Просрочки» совпадали. Просрочка бывает двух видов и подписана:
# «завод N дн» — срок вышел, денег нет; «мы N дн» — деньги пришли, а ВКЛ не погасили.
SHIP_HEAD = ["Поставщик", "Сумма с ВКЛ", "Когда взяли", "Дата отгрузки", "Сырьё", "Завод",
             "Поступление ждём", "Пришло по выписке", "Закрыли ВКЛ", "Просрочка"]
HAS_PERIOD = {i["buyer"] for i in bank_inc if i["from"]}


def render_ship_row(row, x):
    late_factory = x["due"] and not x["paid"] and x["due"] < today
    ws.cell(row, 1, x["supplier"] + (f"  ({x['note']})" if x.get("note") else ""))
    c = ws.cell(row, 2, round(x["amount"])); c.number_format = RUB; c.font = Font(bold=True)
    c = ws.cell(row, 3, x["taken"].strftime("%d.%m.%Y") + (" нал" if x.get("src") == "нал" else ""))
    c.font = Font(size=10, color=GREY if x.get("src") == "нал" else "000000")
    ws.cell(row, 4, x["ship"] or "отгрузки нет")
    ws.cell(row, 5, x["raw"])
    c = ws.cell(row, 6, x["buyer"]); c.font = Font(bold=True, color=G)
    c = ws.cell(row, 7, x["due"].strftime("%d.%m.%Y") if x["due"] else "—")
    c.font = Font(bold=bool(late_factory),
                  color=RED if late_factory else (GREY if x["paid"] else BLUE))
    if x["paid"]:
        c = ws.cell(row, 8, x["paid"]["date"].strftime("%d.%m.%Y")); c.font = Font(bold=True, color=G)
        ok = x.get("closed", 0) >= x["amount"] - 0.5
        c = ws.cell(row, 9, "закрыто" if ok else "НЕТ"); c.font = Font(bold=True, color=G if ok else RED)
        c = ws.cell(row, 10, "—" if ok else f"мы {(today - x['paid']['date']).days} дн")
        c.font = Font(bold=not ok, color=G if ok else RED)
    else:
        c = ws.cell(row, 8, "не пришла" if x["ship_date"] else "?")
        c.font = Font(color=RED if late_factory else GREY)
        ws.cell(row, 9, "—")
        c = ws.cell(row, 10, f"завод {(today - x['due']).days} дн" if late_factory else "—")
        c.font = Font(bold=bool(late_factory), color=RED if late_factory else GREY)
    for col in range(1, NC + 1):
        ws.cell(row, col).border = bd
    for col in (3, 4, 6, 7, 8, 9, 10):
        ws.cell(row, col).alignment = Alignment(horizontal="center")

r = 4
for label, val, color, big in [
    ("ОБЩАЯ СУММА ВКЛ (лимит)", VKL_LIMIT, GREY, True),
    ("ВЗЯЛИ", took, RED, True),
    ("Погасили", -repaid, G, False),
    ("ДОЛГ СЕЙЧАС", debt, RED, True),
    ("ОСТАЛОСЬ ВКЛ (свободно)", VKL_LIMIT - debt, G, True),
    ("Уплачено процентов и комиссий", paid_pct, AMB, False),
]:
    c = ws.cell(r, 1, label); c.font = Font(bold=big, size=12 if big else 11)
    c = ws.cell(r, 2, round(val)); c.number_format = RUB
    c.font = Font(bold=True, size=14 if big else 11, color=color)
    c.fill = PatternFill("solid", fgColor=LT); c.border = bd
    ws.row_dimensions[r].height = 21
    r += 1
r += 1

# ---------- взято под отгрузку: одна таблица, транзит и Менеджер Брянск вместе ----------
for x in under_ship:
    x["raw"] = raw_of(x["buyer"])
for x in mb_ship:
    x["raw"] = f"{x['goods']} · {x['weight']:,.0f} кг × {x['price']:g}".replace(",", " ")
all_ship = sorted(under_ship + mb_ship,
                  key=lambda z: (z["taken"], -z["amount"]))
ship_total = sum(x["amount"] for x in all_ship)

title(r, f"НА КОГО ВЗЯЛИ — ПОД ОТГРУЗКУ  ·  {ship_total:,.0f} ₽".replace(",", " "), size=12, h=24)
r += 1
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NC)
c = ws.cell(r, 1, f"Из них закупка Менеджера Брянск у заготовителей — {mb_total:,.0f} ₽ "
                  f"(в колонке «Когда взяли» помечена «нал»). С ВКЛ на заготовителей ушло "
                  f"{mb_funded:,.0f} ₽, остальные {mb_total - mb_funded:,.0f} ₽ — из оборота, "
                  f"поэтому итог таблицы больше суммы, взятой с ВКЛ.".replace(",", " "))
c.font = Font(size=9, italic=True, color=GREY); r += 1
header(r, SHIP_HEAD)
r += 1
for x in all_ship:
    render_ship_row(r, x)
    r += 1
ws.cell(r, 1, "ИТОГО ПОД ОТГРУЗКУ").font = Font(bold=True, color="FFFFFF")
c = ws.cell(r, 2, round(ship_total)); c.number_format = RUB; c.font = Font(bold=True, color="FFFFFF")
for col in range(1, NC + 1):
    ws.cell(r, col).fill = PatternFill("solid", fgColor=G); ws.cell(r, col).border = bd
r += 2

# ---------- взято не под отгрузку ----------
title(r, f"ВЗЯЛИ НЕ ПОД ОТГРУЗКУ — РАСХОДЫ  ·  {exp_total:,.0f} ₽".replace(",", " "),
      fill=AMB, size=12, h=24)
r += 1
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NC)
c = ws.cell(r, 1, "Под этими деньгами нет отгрузки — своего поступления у них не будет. "
                  "Гасить их можно только из маржи чужих поступлений.")
c.font = Font(size=9, italic=True, color=GREY); r += 1
# Построчно, как в таблице отгрузок: каждый получатель — своя строка.
header(r, ["Получатель", "Сумма с ВКЛ", "Когда взяли", "Подразделение", "Чем закрывать",
           "", "", "", "", ""])
r += 1
for x in sorted(expenses, key=lambda z: (z["taken"], -z["amount"])):
    ws.cell(r, 1, x["supplier"] + (f"  ({x['note']})" if x.get("note") else ""))
    c = ws.cell(r, 2, round(x["amount"])); c.number_format = RUB; c.font = Font(bold=True)
    c = ws.cell(r, 3, x["taken"].strftime("%d.%m.%Y")); c.font = Font(size=10)
    ws.cell(r, 4, x["dept"])
    if "отгрузки будут" in (x.get("note") or ""):
        hint, col = "отгрузки будут с 18.07 — уйдёт в таблицу выше", G
    elif x["supplier"].lower() in WHY:
        hint, col = WHY[x["supplier"].lower()], AMB
    else:
        hint, col = "из маржи ближайшего поступления", GREY
    c = ws.cell(r, 5, hint); c.font = Font(size=9, color=col)
    for col in range(1, NC + 1):
        ws.cell(r, col).border = bd
    for col in (3, 4):
        ws.cell(r, col).alignment = Alignment(horizontal="center")
    r += 1
ws.cell(r, 1, "ИТОГО РАСХОДЫ").font = Font(bold=True, color="FFFFFF")
for col, val in ((2, exp_total),):
    c = ws.cell(r, col, round(val)); c.number_format = RUB; c.font = Font(bold=True, color="FFFFFF")
for col in range(1, NC + 1):
    ws.cell(r, col).fill = PatternFill("solid", fgColor=AMB); ws.cell(r, col).border = bd
r += 2

# План: только БУДУЩИЕ поступления. Просроченные в план не берём — это не деньги, а долг завода,
# и ставить их в строку «придёт» значит врать самим себе.
future = sorted([x for x in all_ship if x["due"] and not x["paid"] and x["due"] >= today],
                key=lambda z: z["due"])
overdue = sorted([x for x in all_ship if x["due"] and not x["paid"] and x["due"] < today],
                 key=lambda z: z["due"])
if overdue:
    od_sum = sum(x["amount"] for x in overdue)
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NC)
    c = ws.cell(r, 1, f"Завод просрочил {od_sum:,.0f} ₽ — в план ниже НЕ включено: "
                      .replace(",", " ")
                      + ", ".join(f"{x['buyer']} {x['amount']:,.0f} ₽ (срок {x['due'].strftime('%d.%m')}, "
                                  f"{(today - x['due']).days} дн)".replace(",", " ") for x in overdue))
    c.font = Font(size=9, bold=True, color=RED); r += 2
if future:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NC)
    c = ws.cell(r, 1, "КОГДА ЗАКРЫВАТЬ РАСХОДЫ — ближайшие поступления")
    c.font = Font(bold=True, size=11, color=AMB); r += 1
    header(r, ["Дата поступления", "Завод", "Придёт не менее", "За отгрузку",
               "", "", "", "", ""])
    r += 1
    for x in future:
        c = ws.cell(r, 1, x["due"].strftime("%d.%m.%Y")); c.font = Font(bold=True, color=BLUE)
        ws.cell(r, 2, x["buyer"])
        c = ws.cell(r, 3, round(x["amount"])); c.number_format = RUB; c.font = Font(bold=True)
        ws.cell(r, 4, f"{x['supplier']}, отгрузка {x['ship']}")
        for col in range(1, NC + 1):
            ws.cell(r, col).border = bd
        for col in (1, 2, 3):
            ws.cell(r, col).alignment = Alignment(horizontal="center")
        r += 1
    r += 1

# ---------- сверка журнала с банком ----------
# Выдача по банку — факт. Расписано — что записано в журнале по получателям.
# Расходятся в мелочах, кроме 09.07: там расписано заметно больше, чем выдано.
title(r, "СВЕРКА С БАНКОМ — по дням снятия", fill=DK, size=12, h=24)
r += 1
header(r, ["Дата снятия", "Выдал банк", "Расписано в журнале", "Разница", "", "", "", "", "", ""])
r += 1
tot_bank = tot_rows = 0
for t in tranches:
    dist = sum(x["amount"] for x in t["rows"])
    diff = dist - t["amount"]
    tot_bank += t["amount"]; tot_rows += dist
    c = ws.cell(r, 1, t["date"].strftime("%d.%m.%Y")); c.alignment = Alignment(horizontal="center")
    c = ws.cell(r, 2, round(t["amount"])); c.number_format = RUB; c.font = Font(bold=True)
    c = ws.cell(r, 3, round(dist)); c.number_format = RUB
    c = ws.cell(r, 4, round(diff) if diff else "сходится"); c.number_format = RUB if diff else "General"
    c.font = Font(bold=bool(diff), color=RED if diff else G)
    c.alignment = Alignment(horizontal="center")
    for col in range(1, NC + 1):
        ws.cell(r, col).border = bd
    r += 1
ws.cell(r, 1, "ИТОГО").font = Font(bold=True, color="FFFFFF")
for col, val in ((2, tot_bank), (3, tot_rows), (4, tot_rows - tot_bank)):
    c = ws.cell(r, col, round(val)); c.number_format = RUB; c.font = Font(bold=True, color="FFFFFF")
for col in range(1, NC + 1):
    ws.cell(r, col).fill = PatternFill("solid", fgColor=DK); ws.cell(r, col).border = bd
r += 2

# ---------- оплата от заводов ----------
inc_per = sorted([x for x in bank_inc if x["date"] >= datetime.date(2026, 6, 5)], key=lambda x: x["date"])
got = sum(x["amount"] for x in inc_per)
title(r, f"ОПЛАТА ОТ ЗАВОДОВ ПО ВЫПИСКЕ  ·  пришло {got:,.0f} ₽, на ВКЛ не пошло НИЧЕГО"
         .replace(",", " "), fill=G, size=12, h=24)
r += 1
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NC)
c = ws.cell(r, 1, f"Единственное гашение линии — 15.07 на {repaid:,.0f} ₽ — сделано не из денег заводов: "
                  f"в тот же день пришли ровно столько же от ООО «НЕГАБАРИТ-ТРАНС» за ТЭУ "
                  f"(счёт 201 от 15.07) и сразу ушли на ВКЛ. Это прокрутка линии.".replace(",", " "))
c.font = Font(size=9, italic=True, color=GREY); r += 1
header(r, ["Дата", "Заводы", "Пришло за день", "Пошло на ВКЛ", "", "", "", "", ""])
r += 1
# Группируем по дням: гашение в выписке одно на день, а платежей в этот день может быть
# несколько (15.07 платили и ББФ, и Промсталь). Иначе одно гашение вычиталось бы из каждого.
by_day = {}
for x in inc_per:
    e = by_day.setdefault(x["date"], {"sum": 0, "who": set()})
    e["sum"] += x["amount"]; e["who"].add(x["buyer"])
for d, e in sorted(by_day.items()):
    c = ws.cell(r, 1, d.strftime("%d.%m.%Y")); c.alignment = Alignment(horizontal="center")
    c = ws.cell(r, 2, ", ".join(sorted(e["who"])))
    c.font = Font(bold=True, color=G); c.alignment = Alignment(horizontal="center")
    c = ws.cell(r, 3, round(e["sum"], 2)); c.number_format = RUB; c.font = Font(bold=True)
    c = ws.cell(r, 4, "0"); c.font = Font(bold=True, color=RED)
    c.alignment = Alignment(horizontal="center")
    for col in range(1, NC + 1):
        ws.cell(r, col).border = bd
    r += 1
ws.cell(r, 2, "ИТОГО").font = Font(bold=True, color="FFFFFF")
c = ws.cell(r, 3, round(got)); c.number_format = RUB; c.font = Font(bold=True, color="FFFFFF")
c = ws.cell(r, 4, 0); c.number_format = RUB; c.font = Font(bold=True, color="FFFFFF")
for col in range(1, NC + 1):
    ws.cell(r, col).fill = PatternFill("solid", fgColor=G); ws.cell(r, col).border = bd
r += 2

for note in [
    f"Взято по банку {took:,.0f} ₽ = журнал {sum(t['amount'] for t in tranches):,.0f} ₽.".replace(",", " "),
    "Сроки и сырьё: " + " · ".join(f"{b} {terms_label(b)}, {raw_of(b)}" for b in REF) +
    " — справочник Покупатели-поставщики.xlsx.",
    "«Пришло по выписке»: дата — приход от завода; «не пришла» — срок ещё не наступил или деньги не пришли; "
    "«?» — Л-Пак и Рустара пишут в назначении номер счёта, а не период отгрузок, привязать нечем.",
    "Суммы — закупочные. Завод платит больше, на маржу; за счёт неё и гасятся расходы.",
]:
    ws.cell(r, 1, note).font = Font(size=9, italic=True, color=GREY)
    r += 1

wb.save(OUT)
print(f"✔ {OUT}")
print(f"  лимит {VKL_LIMIT:,} · взяли {took:,.0f} · долг {debt:,.0f} · осталось {VKL_LIMIT-debt:,.0f}".replace(",", " "))
print(f"  под отгрузку {sum(x['amount'] for x in under_ship):,.0f} · расходы {exp_total:,.0f}".replace(",", " "))
print(f"  проценты и комиссии по банку {paid_pct:,.0f}".replace(",", " "))
