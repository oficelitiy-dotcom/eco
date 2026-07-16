#!/usr/bin/env python3
"""ВКЛ: сколько взяли, по каким дням, кому ушло, когда заплатит завод.

Источники:
  ВКЛ.xlsx (оцифровка рукописного журнала)      — транши и поставщики
  выписки Уралсиба по счетам …4167 / …9004168   — факт выдач и приходов от заводов
  Покупатели-поставщики.xlsx                    — сроки оплаты заводов
"""
import openpyxl, os, re, glob, datetime
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

home = os.path.expanduser("~")
SRC = home + "/Downloads/Telegram Desktop/ВКЛ.xlsx"
BUYERS_REF = home + "/Downloads/Покупатели-поставщики.xlsx"
AS_OF = "2026-07-16"
_d = AS_OF[8:] + "." + AS_OF[5:7] + "." + AS_OF[:4]
OUT = home + f"/Downloads/ВКЛ — {_d}.xlsx"

VKL_LIMIT = 15_000_000
OUR_ACC = {"40702810602350004167", "40702810602359004168"}
BUYER_INN = {"3254005978": "ББФ", "4825047455": "Л-Пак", "5720023917": "ОМП", "9728061252": "Рустара"}

# --- рукописный журнал: дата отгрузки + пометка «кому» (заказчик, 16.07.2026) ---
# «картон» = ББФ, «л-пак» = Л-Пак, «биг-бег» = Рустара. Ключ: (дата транша, поставщик в ВКЛ.xlsx).
SHIP = {
    ("2026-06-05", "агроторг"):          ("",                 "картон"),
    ("2026-06-05", "сергей тула"):       ("04.06.2026",       "картон (л-пак)"),
    ("2026-06-16", "максим гофра"):      ("04.06.2026",       "картон"),
    ("2026-06-16", "дина орёл"):         ("04.06.2026",       "ББФ картон"),
    ("2026-06-16", "сергей тула"):       ("02.06.2026",       "л-пак"),
    ("2026-06-16", "цессор"):            ("",                 "картон"),
    ("2026-06-18", "арион"):             ("18.06.2026",       "картон"),
    ("2026-06-18", "коломна"):           ("",                 "картон"),
    ("2026-06-18", "тарас"):             ("17.06.2026",       "картон"),
    ("2026-06-18", "гофра"):             ("",                 "картон"),
    ("2026-06-18", "владимир людиново"): ("18.06.2026",       "картон"),
    ("2026-06-29", "тарас"):             ("26.06.2026",       "картон"),
    ("2026-06-29", "лот"):               ("",                 "картон"),
    ("2026-06-29", "сергиев посад"):     ("",                 "картон"),
    ("2026-06-29", "дина"):              ("27.06–28.06.2026", "картон"),
    ("2026-07-03", "тарас"):             ("03.07.2026",       "картон"),
    ("2026-07-03", "валера"):            ("02.07.2026",       "картон"),
    ("2026-07-03", "орион"):             ("28.06.2026",       "картон"),
    ("2026-07-03", "ип исаев"):          ("30.06.2026",       "биг-бег"),
    ("2026-07-06", "дина орёл"):         ("03.07–06.07.2026", "картон"),
    ("2026-07-06", "тарас"):             ("03.07.2026",       "картон"),
    ("2026-07-06", "лот коломна"):       ("",                 "картон"),
}
# 29.06/355 000 в ВКЛ.xlsx записано «лот», в рукописи «С. Посад» (заказчик, 16.07.2026)
RENAME = {("2026-06-29", "лот"): "Сергиев Посад"}
DEPT_KEYS = {"транзит", "менеджер брянск", "логистика", "а.с.", "иные расходы"}


def buyer_of(mark):
    m = mark.lower()
    if "л-пак" in m or "лпак" in m:
        return "Л-Пак"
    if "биг" in m:
        return "Рустара"
    if "ббф" in m or "картон" in m:
        return "ББФ"
    return ""


# --- сроки оплаты заводов из справочника (не из хардкода в других скриптах: он устарел) ---
def load_terms():
    ws = openpyxl.load_workbook(BUYERS_REF, data_only=True)["Покупатели"]
    ref = [(str(r[0]).strip().lower(), r[4], r[5]) for r in ws.iter_rows(values_only=True)
           if r and r[0] and str(r[0]).strip() != "Название компании"]
    out = {}
    for short in ("ББФ", "Л-Пак", "Рустара", "ОМП"):
        # startswith, а не «in»: «омп» встречается внутри «Сырьевая Самарская компАНИЯ»
        hit = next((x for x in ref if x[0].startswith(short.lower())), None)
        if not hit or not isinstance(hit[1], (int, float)):
            raise SystemExit(f"Нет срока оплаты для «{short}» в {BUYERS_REF}")
        out[short] = (int(hit[1]), str(hit[2] or "кал.дней").strip())
    return out


TERMS = load_terms()


def due_date(d, buyer):
    """«банк.дней» = рабочие дни (пн-пт), производственный календарь не учитываем."""
    if not d or buyer not in TERMS:
        return None
    days, kind = TERMS[buyer]
    if "банк" in kind:
        cur = d
        while days > 0:
            cur += datetime.timedelta(days=1)
            if cur.weekday() < 5:
                days -= 1
        return cur
    return d + datetime.timedelta(days=days)


def terms_label(b):
    days, kind = TERMS[b]
    return f"{days} {'банк.' if 'банк' in kind else 'кал.'} дн"


def ship_date(s):
    """Для диапазона («27.06–28.06») берём последнюю дату — отсрочка идёт от конца отгрузки."""
    if not s:
        return None
    y = re.search(r"(\d{4})", s)
    dd = re.findall(r"(\d{2})\.(\d{2})", s)
    if not (y and dd):
        return None
    return datetime.date(int(y.group(1)), int(dd[-1][1]), int(dd[-1][0]))


# --- выписки: имена файлов разные, документы дублируются между выгрузками ---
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


def load_bank():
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
            kind = ("выдача" if "Выдача кредита" in p else
                    "гашение" if "Гашение кредита" in p else "проценты")
            vkl.append({"date": d, "amount": a, "kind": kind})
        inn = _f(doc, "ПлательщикИНН")
        if inn in BUYER_INN and rcv in OUR_ACC:
            # ББФ пишет период отгрузок — по нему платёж привязывается к отгрузке.
            # У Л-Пак / Рустары / ОМП в назначении номер счёта, периода нет.
            m = re.search(r"ЗА ПЕРИОД С ([\d.]+)Г?\.?\s*ПО ([\d.]+)", p, re.I)
            inc.append({"date": d, "buyer": BUYER_INN[inn], "amount": a,
                        "from": _dt(m.group(1).rstrip(".")) if m else None,
                        "to": _dt(m.group(2).rstrip(".")) if m else None})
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
        if not raw or (not (o or "").strip() and raw.lower() in DEPT_KEYS):
            raw = "(не указан)"
        ship, mark = SHIP.get((iso, raw.lower()), ("", ""))
        b = buyer_of(mark)
        sd = ship_date(ship)
        cur["rows"].append({"supplier": RENAME.get((iso, raw.lower()), raw), "amount": float(q),
                            "ship": ship, "buyer": b, "ship_date": sd, "due": due_date(sd, b),
                            "taken": cur["date"]})

bank_vkl, bank_inc = load_bank()
took = sum(x["amount"] for x in bank_vkl if x["kind"] == "выдача")
repaid = sum(x["amount"] for x in bank_vkl if x["kind"] == "гашение")
pct = sum(x["amount"] for x in bank_vkl if x["kind"] == "проценты")
journal = sum(t["amount"] for t in tranches)

HAS_PERIOD = {x["buyer"] for x in bank_inc if x["from"]}
for t in tranches:
    for x in t["rows"]:
        x["paid"] = next((i for i in bank_inc if i["buyer"] == x["buyer"] and i["from"]
                          and x["ship_date"] and i["from"] <= x["ship_date"] <= i["to"]), None)

# выдачи банка, которых нет в журнале
left = {}
for x in bank_vkl:
    if x["kind"] == "выдача":
        left[(x["date"], x["amount"])] = left.get((x["date"], x["amount"]), 0) + 1
for t in tranches:
    k = (t["date"], t["amount"])
    if left.get(k):
        left[k] -= 1
unlogged = sorted([(d, a) for (d, a), c in left.items() for _ in range(c)])

# --- вывод ---
G, DK, LT = "166534", "14532D", "ECFDF5"
RED, BLUE, GREY = "B91C1C", "1D4ED8", "6B7280"
RUB = '#,##0" ₽"'
thin = Side(style="thin", color="D1FAE5"); bd = Border(thin, thin, thin, thin)
NC = 7
today = datetime.date.fromisoformat(AS_OF)

wb = openpyxl.Workbook(); ws = wb.active; ws.title = "ВКЛ"
ws.sheet_view.showGridLines = False
for i, w in enumerate([28, 16, 17, 11, 19, 19, 13], 1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=NC)
c = ws.cell(1, 1, "ВКЛ — что взяли и когда заплатят заводы")
c.font = Font(bold=True, size=16, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=G)
c.alignment = Alignment(horizontal="center", vertical="center"); ws.row_dimensions[1].height = 34
ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=NC)
c = ws.cell(2, 1, f"договор 0235-GD1/00013 · на {_d}")
c.font = Font(size=10, color=GREY); c.alignment = Alignment(horizontal="center")

r = 4
for label, val, color, big in [
    ("ВЗЯТО С ВКЛ ВСЕГО", took, RED, True),
    ("Погашено", -repaid, G, False),
    ("Долг по ВКЛ", took - repaid, RED, True),
    ("Свободно из лимита 15 000 000", VKL_LIMIT - (took - repaid), G, False),
    ("Проценты и комиссии", pct, GREY, False),
]:
    c = ws.cell(r, 1, label); c.font = Font(bold=big, size=12 if big else 11)
    c = ws.cell(r, 2, round(val)); c.number_format = RUB
    c.font = Font(bold=True, size=14 if big else 12, color=color)
    c.fill = PatternFill("solid", fgColor=LT); c.border = bd
    ws.row_dimensions[r].height = 22
    r += 1
r += 1

HEAD = ["Поставщик", "Заплатили с ВКЛ", "Дата отгрузки", "Завод",
        "Срок: завод платит", "Факт: завод заплатил", ""]
for t in tranches:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NC)
    c = ws.cell(r, 1, f"{t['date'].strftime('%d.%m.%Y')}  —  ВЗЯТО {t['amount']:,.0f} ₽".replace(",", " "))
    c.font = Font(bold=True, size=12, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=G)
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[r].height = 24; r += 1
    for i, h in enumerate(HEAD, 1):
        c = ws.cell(r, i, h); c.font = Font(bold=True, size=9, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=DK); c.border = bd
        c.alignment = Alignment(horizontal="center")
    r += 1
    for x in sorted(t["rows"], key=lambda z: -z["amount"]):
        ws.cell(r, 1, x["supplier"]).border = bd
        c = ws.cell(r, 2, round(x["amount"])); c.number_format = RUB; c.font = Font(bold=True); c.border = bd
        c = ws.cell(r, 3, x["ship"]); c.alignment = Alignment(horizontal="center"); c.border = bd
        c = ws.cell(r, 4, x["buyer"]); c.alignment = Alignment(horizontal="center"); c.border = bd
        c.font = Font(bold=True, color=G)
        late = x["due"] and not x["paid"] and x["due"] < today
        c = ws.cell(r, 5, x["due"].strftime("%d.%m.%Y") if x["due"] else "")
        c.alignment = Alignment(horizontal="center"); c.border = bd
        c.font = Font(bold=bool(late), color=RED if late else (GREY if x["paid"] else BLUE))
        if x["paid"]:
            c = ws.cell(r, 6, x["paid"]["date"].strftime("%d.%m.%Y")); c.font = Font(bold=True, color=G)
        elif x["buyer"] in HAS_PERIOD and x["ship_date"]:
            c = ws.cell(r, 6, "нет"); c.font = Font(color=RED)
        elif x["buyer"] and x["ship_date"]:
            c = ws.cell(r, 6, "?"); c.font = Font(color=GREY)
        ws.cell(r, 6).alignment = Alignment(horizontal="center"); ws.cell(r, 6).border = bd
        r += 1
    r += 1

if unlogged:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NC)
    c = ws.cell(r, 1, f"ВЗЯТО, НО НЕ РАСПИСАНО В ЖУРНАЛЕ — {sum(a for _, a in unlogged):,.0f} ₽".replace(",", " "))
    c.font = Font(bold=True, size=12, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=RED)
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[r].height = 24; r += 1
    for d, a in unlogged:
        ws.cell(r, 1, d.strftime("%d.%m.%Y") + " — выдача по банку").border = bd
        c = ws.cell(r, 2, round(a)); c.number_format = RUB; c.font = Font(bold=True); c.border = bd
        c = ws.cell(r, 3, "кому — неизвестно"); c.font = Font(size=9, color=GREY); c.border = bd
        for col in (4, 5, 6, 7):
            ws.cell(r, col).border = bd
        r += 1
    r += 1

# --- завод заплатил → должны были вернуть эту закупку на ВКЛ ---
# По каждой оплаченной отгрузке: в день прихода от завода надо было погасить ВКЛ на сумму закупки.
# Гашение того дня раскидываем по позициям этого дня (хватило — закрыто, не хватило — остаток висит).
rep_by_day = {}
for x in bank_vkl:
    if x["kind"] == "гашение":
        rep_by_day[x["date"]] = rep_by_day.get(x["date"], 0) + x["amount"]

closed_rows, avail = [], dict(rep_by_day)
for x in sorted((p for t in tranches for p in t["rows"] if p["paid"]),
                key=lambda z: (z["paid"]["date"], -z["amount"])):
    day = x["paid"]["date"]
    take = min(avail.get(day, 0), x["amount"])
    avail[day] = avail.get(day, 0) - take
    closed_rows.append({"row": x, "day": day, "closed": take, "left": x["amount"] - take})

need = sum(c["row"]["amount"] for c in closed_rows)
did = sum(c["closed"] for c in closed_rows)

ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NC)
c = ws.cell(r, 1, f"ЗАВОД ЗАПЛАТИЛ — НАДО БЫЛО ЗАКРЫТЬ ВКЛ. НЕ ЗАКРЫТО {need - did:,.0f} ₽".replace(",", " "))
c.font = Font(bold=True, size=12, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=RED)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws.row_dimensions[r].height = 24; r += 1
for i, h in enumerate(["Поставщик", "Взято с ВКЛ", "Когда взяли с ВКЛ", "Должны были закрыть",
                       "Закрыто на ВКЛ", "Не закрыто", "Просрочка"], 1):
    c = ws.cell(r, i, h); c.font = Font(bold=True, size=9, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor=DK); c.border = bd
    c.alignment = Alignment(horizontal="center")
r += 1
for cr in closed_rows:
    x, ok = cr["row"], cr["left"] == 0
    ws.cell(r, 1, x["supplier"]).border = bd
    c = ws.cell(r, 2, round(x["amount"])); c.number_format = RUB; c.font = Font(bold=True); c.border = bd
    c = ws.cell(r, 3, x["taken"].strftime("%d.%m.%Y"))
    c.border = bd; c.alignment = Alignment(horizontal="center")
    c = ws.cell(r, 4, cr["day"].strftime("%d.%m.%Y") + " — завод заплатил")
    c.border = bd; c.alignment = Alignment(horizontal="center"); c.font = Font(size=9)
    c = ws.cell(r, 5, round(cr["closed"])); c.number_format = RUB
    c.font = Font(bold=True, color=G); c.border = bd
    c = ws.cell(r, 6, round(cr["left"])); c.number_format = RUB
    c.font = Font(bold=True, color=RED if cr["left"] else GREY); c.border = bd
    days = (today - cr["day"]).days
    c = ws.cell(r, 7, "закрыто" if ok else f"{days} дн")
    c.border = bd; c.alignment = Alignment(horizontal="center")
    c.font = Font(bold=not ok, color=G if ok else RED)
    r += 1
ws.cell(r, 1, "ИТОГО").font = Font(bold=True, color="FFFFFF")
for col, val in ((2, need), (5, did), (6, need - did)):
    c = ws.cell(r, col, round(val)); c.number_format = RUB
    c.font = Font(bold=True, color="FFFFFF")
for col in range(1, NC + 1):
    ws.cell(r, col).fill = PatternFill("solid", fgColor=G); ws.cell(r, col).border = bd
r += 2

for note in [
    f"Взято по банку {took:,.0f} ₽ = журнал {journal:,.0f} ₽ + не расписано {took - journal:,.0f} ₽.".replace(",", " "),
    f"Всего заводы заплатили {sum(x['amount'] for x in bank_inc if x['date'] >= datetime.date(2026,6,5)):,.0f} ₽ "
    f"с 05.06, а на ВКЛ вернулось {repaid:,.0f} ₽ — гашение было одно, 15.07.".replace(",", " "),
    "«Не закрыто» — деньги от завода пришли, но гашения ВКЛ в этот день не было (или не хватило). "
    "Гашение дня разнесено по позициям этого же дня.",
    "Сроки: " + " · ".join(f"{b} {terms_label(b)}" for b in TERMS) + " — справочник Покупатели-поставщики.xlsx.",
    "«Заплатили с ВКЛ» — деньги ушли от нас поставщику. «Завод заплатил» — деньги пришли к нам от завода "
    "(опознаём в выписке по ИНН завода, привязываем по периоду отгрузок из назначения платежа).",
    "Дата в «Завод заплатил» не значит, что завод перевёл именно эту сумму: он платит за период целиком. "
    "Например, приход 01.07 был на 1 816 291 ₽ и закрыл все отгрузки недели, а не только наши.",
    "«нет» — приход не найден; «?» — Л-Пак и Рустара пишут в назначении номер счёта, а не период отгрузок, "
    "привязать нечем.",
    "Суммы в «Заплатили с ВКЛ» — закупочные. Завод платит больше, на маржу.",
]:
    ws.cell(r, 1, note).font = Font(size=9, italic=True, color=GREY)
    r += 1

wb.save(OUT)
print(f"✔ {OUT}")
print(f"  взято {took:,.0f} · погашено {repaid:,.0f} · долг {took-repaid:,.0f}".replace(",", " "))
print(f"  журнал {journal:,.0f} · не расписано {took-journal:,.0f} · траншей {len(tranches)}".replace(",", " "))
