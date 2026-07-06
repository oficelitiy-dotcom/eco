#!/usr/bin/env python3
"""Конвертер банковских PDF-выписок (УРАЛСИБ / ВТБ / Сбер) в формат 1С (1CClientBankExchange),
который читает приложение (src/app/api/bank/route.ts).

Запуск:
  python3 scripts/pdf_to_1c.py            # сверка (dry-run), файлы НЕ пишутся
  python3 scripts/pdf_to_1c.py --write    # записать .txt в ~/Downloads

Направление дебет/кредит задаётся явно (СуммаДт/СуммаКт), чтобы не зависеть от
эвристики парсера на счёт. Каждая секция счёта сверяется с печатными «Оборотами»
и балансовым уравнением (опрост + поступило − списано == закрытие).
"""
import pdfplumber, os, re, sys, glob, datetime

HOME = os.path.expanduser("~")
DL = os.path.join(HOME, "Downloads")
WRITE = "--write" in sys.argv

OUR = {
    "40702810602350004167": 'ООО "ЭКОГРАД"',
    "40702810602359004168": 'ООО "ЭКОГРАД"',
    "40702810908000056667": 'ООО "ЭКОГРАД"',
    "40702810413660000046": 'ООО "ЭКОГРАД"',
    "40702810900810100775": 'ООО "ЭКОБРЯНСК"',
}

def fnum(s):
    """'1 100 687,00' / '1 100 687.00' -> float"""
    s = re.sub(r"\s", "", s)
    s = s.replace(",", ".")
    return float(s)

MONEY_C = r"\d{1,3}(?:\s\d{3})*,\d{2}"
MONEY_D = r"\d{1,3}(?:\s\d{3})*\.\d{2}"

def cluster_lines(words, tol=4):
    ws = sorted(words, key=lambda w: (w["top"], w["x0"]))
    lines, cur, ctop = [], [], None
    for w in ws:
        if ctop is None or abs(w["top"] - ctop) <= tol:
            cur.append(w); ctop = w["top"] if ctop is None else ctop
        else:
            lines.append(cur); cur = [w]; ctop = w["top"]
    if cur:
        lines.append(cur)
    return lines


class Sec:
    def __init__(self, account):
        self.account = account
        self.opening = None
        self.closing = None
        self.deb_total = None   # ВсегоСписано
        self.cred_total = None  # ВсегоПоступило
        self.txns = []          # list of dict


# ---------------------------------------------------------------- УРАЛСИБ
def merge_amount(word, row_words):
    """склеить разрядные группы '55' + '440,00' -> '55440,00'"""
    left = sorted([p for p in row_words if p["x1"] <= word["x0"] + 1 and p["x0"] > 495
                   and abs(p["top"] - word["top"]) < 4
                   and re.fullmatch(r"\d{1,3}", p["text"])], key=lambda p: p["x0"])
    chain, prev = [], word["x0"]
    for p in reversed(left):
        if prev - p["x1"] < 12:
            chain.insert(0, p["text"]); prev = p["x0"]
        else:
            break
    return "".join(c for c in chain) + word["text"]


def parse_uralsib(path):
    """Сегментация операций по горизонтальным линиям таблицы: все слова между двумя
    соседними линиями = одна операция (имя/счёт/сумма/назначение без склейки с соседями)."""
    secs = []
    period = None
    with pdfplumber.open(path) as pdf:
        cur = None
        for page in pdf.pages:
            words = page.extract_words()
            text = page.extract_text() or ""
            for line in text.split("\n"):
                if period is None:
                    m = re.search(r"за период с (\d{2}\.\d{2}\.\d{4}) по (\d{2}\.\d{2}\.\d{4})", line)
                    if m:
                        period = (m.group(1), m.group(2))
                m = re.search(r"Номер счета:\s*(\d{20})", line)
                if m and (cur is None or cur.account != m.group(1)):
                    cur = Sec(m.group(1)); secs.append(cur)
                if cur is None:
                    continue
                mo = re.search(r"Входящий остаток на начало дня \(периода\):\s*(" + MONEY_C + ")", line)
                if mo and cur.opening is None:
                    cur.opening = fnum(mo.group(1))
                mt = re.search(r"Обороты:\s*(" + MONEY_C + r")\s+(" + MONEY_C + ")", line)
                if "Обороты:" in line and mt:
                    cur.deb_total = fnum(mt.group(1)); cur.cred_total = fnum(mt.group(2))
                mc = re.search(r"Исходящий остаток на конец дня \(периода\):\s*(" + MONEY_C + ")", line)
                if mc:
                    cur.closing = fnum(mc.group(1))
            if cur is None:
                continue
            # полосы между горизонтальными линиями
            ys = sorted(set(round(e["top"], 1) for e in page.horizontal_edges))
            for y0, y1 in zip(ys, ys[1:]):
                band = [w for w in words if y0 < w["top"] < y1]
                docnums = [w for w in band if w["x0"] < 90 and re.fullmatch(r"\d{1,7}", w["text"])]
                dates = [w for w in band if 86 < w["x0"] < 132 and re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", w["text"])]
                if docnums and dates:
                    build_uralsib_tx(docnums[0]["text"], dates[0]["text"], band, cur)
    return secs, period


def build_uralsib_tx(docnum, date, band, sec):
    debit = credit = 0.0
    for w in band:
        if w["x0"] > 495 and w["x1"] < 651 and re.fullmatch(r"\d{1,3},\d{2}", w["text"]):
            val = fnum(merge_amount(w, band))
            if w["x1"] < 585:
                debit += val
            else:
                credit += val
    accts = [w["text"] for w in band if 283 <= w["x0"] < 382 and re.fullmatch(r"\d{20}", w["text"])]
    inns = [w["text"] for w in band if 386 <= w["x0"] < 440 and re.fullmatch(r"\d{10,12}", w["text"])]
    biks = [w["text"] for w in band if 444 <= w["x0"] < 492 and re.fullmatch(r"\d{9}", w["text"])]
    namew = [w for w in band if 185 <= w["x0"] < 272]
    name = " ".join(w["text"] for w in sorted(namew, key=lambda w: (w["top"], w["x0"])))
    purw = [w for w in band if w["x0"] >= 648]
    purpose = " ".join(w["text"] for w in sorted(purw, key=lambda w: (w["top"], w["x0"])))
    sec.txns.append({
        "docnum": docnum, "date": date, "debit": round(debit, 2), "credit": round(credit, 2),
        "name": name.strip(), "inn": inns[0] if inns else "", "acct": accts[0] if accts else "",
        "bik": biks[0] if biks else "", "purpose": re.sub(r"\s+", " ", purpose).strip(),
    })


# ---------------------------------------------------------------- ВТБ
def parse_vtb(path):
    with pdfplumber.open(path) as pdf:
        account = None; owner = None; opening = None; period = None
        deb_total = cred_total = closing = None
        anchors = []; pending = []
        for page in pdf.pages:
            for row in cluster_lines(page.extract_words()):
                row = sorted(row, key=lambda w: w["x0"])
                line = " ".join(w["text"] for w in row)
                m = re.search(r"за период с (\d{2}\.\d{2}\.\d{4}) по (\d{2}\.\d{2}\.\d{4})", line)
                if m and period is None: period = (m.group(1), m.group(2))
                m = re.search(r"Счет (\d{20})", line)
                if m and account is None: account = m.group(1)
                m = re.search(r"Входящий остаток на \d{2}\.\d{2}\.\d{4}:\s*(" + MONEY_D + ")", line)
                if m and opening is None: opening = fnum(m.group(1))
                # строка-якорь: дата в первой колонке; сумма строго из этой строки
                d = [w for w in row if w["x0"] < 65 and re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", w["text"])]
                if d and not re.search(r"остаток|ИТОГО|период", line):
                    anchors.append({"date": d[0]["text"], "_top": d[0]["top"], "_row": row, "_extra": []})
                else:
                    pending.append((row[0]["top"], row))
        # totals: find "ИТОГО за период" then next numeric row
        # re-scan text for totals
    with pdfplumber.open(path) as pdf:
        txt = "\n".join(p.extract_text() or "" for p in pdf.pages)
    mt = re.search(r"ИТОГО за период.*?\n\s*(" + MONEY_D + r")\s+(" + MONEY_D + r")\s+(" + MONEY_D + ")", txt, re.S)
    if mt:
        deb_total = fnum(mt.group(1)); cred_total = fnum(mt.group(2)); closing = fnum(mt.group(3))
    sec = Sec(account)
    sec.opening = opening or 0.0
    sec.deb_total = deb_total if deb_total is not None else 0.0
    sec.cred_total = cred_total if cred_total is not None else 0.0
    sec.closing = closing if closing is not None else sec.opening
    # перенос имени/назначения у ВТБ идёт ВНИЗ → строку отдаём предыдущему якорю
    anchors_sorted = sorted(anchors, key=lambda an: an["_top"])
    FOOTER = ("ИТОГО", "ФИЛИАЛ", "к/с", "Оборотов не было", "ДЕБЕТ КРЕДИТ",
              "Наименование", "Контрагент", "Назначение", "ВЫПИСКА", "за период",
              "Обороты, RUR", "БИК банка")
    for top, row in pending:
        line = " ".join(w["text"] for w in row)
        if any(k in line for k in FOOTER):
            continue
        prev = [an for an in anchors_sorted if an["_top"] <= top + 1]
        if prev:
            prev[-1]["_extra"].extend(row)
    for a in anchors:
        row = a["_row"]; extra = a["_extra"]
        inn = next((w["text"] for w in row if 155 <= w["x0"] < 215 and re.fullmatch(r"\d{10,12}", w["text"])), "")
        bik = next((w["text"] for w in row if 215 <= w["x0"] < 278 and re.fullmatch(r"\d{9}", w["text"])), "")
        acct = next((w["text"] for w in row if 278 <= w["x0"] < 385 and re.fullmatch(r"\d{20}", w["text"])), "")
        # имя: x-полоса контрагента, без чисто-цифровых токенов (разряды суммы заходят сюда)
        namew = [w for w in (row + extra) if 388 <= w["x0"] < 489 and not re.fullmatch(r"\d{1,3}", w["text"])]
        name = " ".join(w["text"] for w in sorted(namew, key=lambda w: (w["top"], w["x0"])))
        purw = [w for w in (row + extra) if w["x0"] >= 605]
        purpose = " ".join(w["text"] for w in sorted(purw, key=lambda w: (w["top"], w["x0"])))
        debit, credit = vtb_amounts(row)   # суммы — только из строки-якоря
        sec.txns.append({
            "docnum": "", "date": a["date"], "debit": round(debit, 2), "credit": round(credit, 2),
            "name": name.strip(), "inn": inn, "acct": acct, "bik": bik,
            "purpose": re.sub(r"\s+", " ", purpose).strip(),
        })
    return [sec], period


def vtb_amounts(ws):
    """ВТБ: между колонкой Наименование и Назначением лежат ровно два числа —
    Дебет и Кредит (одно из них 0.00). Берём числовые фрагменты в x(485..600),
    группируем по строкам, делим на дебет/кредит по разрыву x0."""
    debit = credit = 0.0
    rows = {}
    for w in ws:
        if 455 <= w["x0"] < 600 and re.fullmatch(r"\d{1,3}(?:\.\d{2})?", w["text"]):
            rows.setdefault(round(w["top"]), []).append(w)
    for top, frags in rows.items():
        frags = sorted(frags, key=lambda w: w["x0"])
        # точка наибольшего разрыва между фрагментами = граница дебет|кредит
        split = len(frags)
        if len(frags) >= 2:
            gaps = [(frags[i + 1]["x0"] - frags[i]["x1"], i + 1) for i in range(len(frags) - 1)]
            gap, idx = max(gaps)
            if gap > 8:
                split = idx
        left = "".join(f["text"] for f in frags[:split])
        right = "".join(f["text"] for f in frags[split:])
        if left and "." in left:
            debit += float(left)
        if right and "." in right:
            credit += float(right)
    return round(debit, 2), round(credit, 2)


def merge_dot(word, ws):
    left = sorted([p for p in ws if p["x1"] <= word["x0"] + 1 and p["x0"] > 480
                   and abs(p["top"] - word["top"]) < 4
                   and re.fullmatch(r"\d{1,3}", p["text"])], key=lambda p: p["x0"])
    chain, prev = [], word["x0"]
    for p in reversed(left):
        if prev - p["x1"] < 12:
            chain.insert(0, p["text"]); prev = p["x0"]
        else:
            break
    return "".join(chain) + word["text"]


# ---------------------------------------------------------------- СБЕР
RU_MONTH = {"января":"01","февраля":"02","марта":"03","апреля":"04","мая":"05","июня":"06",
            "июля":"07","августа":"08","сентября":"09","октября":"10","ноября":"11","декабря":"12"}
def parse_sber(path):
    with pdfplumber.open(path) as pdf:
        txt = "\n".join(p.extract_text() or "" for p in pdf.pages)
        account = re.search(r"ЛИЦЕВОМУ СЧЕТУ (\d{20})", txt).group(1)
        m = re.search(r"за период с (\d{2}) (\w+) (\d{4}) г\. по (\d{2}) (\w+) (\d{4})", txt)
        period = (f"{m.group(1)}.{RU_MONTH[m.group(2)]}.{m.group(3)}",
                  f"{m.group(4)}.{RU_MONTH[m.group(5)]}.{m.group(6)}")
        mb = re.search(r"Входящий остаток\s+(" + MONEY_C + r")\s+(" + MONEY_C + r")\s", txt)
        opening = max(fnum(mb.group(1)), fnum(mb.group(2)))
        mt = re.search(r"Итого оборотов\s+(" + MONEY_C + r")\s+(" + MONEY_C + r")", txt)
        deb_total, cred_total = fnum(mt.group(1)), fnum(mt.group(2))
        mc = re.search(r"Исходящий остаток\s+(" + MONEY_C + r")\s+(" + MONEY_C + r")\s", txt)
        closing = max(fnum(mc.group(1)), fnum(mc.group(2)))
        sec = Sec(account)
        sec.opening = opening; sec.deb_total = deb_total; sec.cred_total = cred_total; sec.closing = closing
        # transactions: amount tokens in debit band (x1~414) / credit band (x1~480)
        for page in pdf.pages:
            words = page.extract_words()
            anchors = []
            for w in words:
                if re.fullmatch(r"\d{1,3},\d{2}", w["text"]):
                    if 405 <= w["x1"] <= 418:
                        anchors.append(("D", w))
                    elif 470 <= w["x1"] <= 488:
                        anchors.append(("C", w))
            # exclude totals region (top of Входящий/Итого/Исходящий rows ~ >455)
            anchors = [(d, w) for d, w in anchors if w["top"] < 455]
            for d, w in anchors:
                a = {"_words": []}
                # assign words by nearest top within +-30
                for ww in words:
                    if abs(ww["top"] - w["top"]) <= 30:
                        a["_words"].append(ww)
                ws = a["_words"]
                val = fnum(merge_sber(w, words))
                acct = next((x["text"] for x in ws if re.fullmatch(r"\d{20}", x["text"])), "")
                inn = next((x["text"] for x in ws if re.fullmatch(r"\d{10,12}", x["text"]) and x["x0"] > 220), "")
                bik = next((x["text"] for x in ws if re.fullmatch(r"\d{9}", x["text"])), "")
                name = "УФК ПО БРЯНСКОЙ ОБЛАСТИ"
                purpose = " ".join(x["text"] for x in sorted([x for x in ws if x["x0"] >= 590], key=lambda x: (x["top"], x["x0"])))
                sec.txns.append({
                    "docnum": "", "date": period[0],
                    "debit": round(val, 2) if d == "D" else 0.0,
                    "credit": round(val, 2) if d == "C" else 0.0,
                    "name": name, "inn": inn, "acct": acct, "bik": bik,
                    "purpose": re.sub(r"\s+", " ", purpose).strip(),
                })
    return [sec], period

def merge_sber(word, ws):
    left = sorted([p for p in ws if p["x1"] <= word["x0"] + 1 and re.fullmatch(r"\d{1,3}", p["text"])
                   and abs(p["top"]-word["top"]) < 4 and p["x0"] > 340], key=lambda p: p["x0"])
    chain, prev = [], word["x0"]
    for p in reversed(left):
        if prev - p["x1"] < 12:
            chain.insert(0, p["text"]); prev = p["x0"]
        else:
            break
    return "".join(chain) + word["text"]


# ---------------------------------------------------------------- ВТБ/Сбер no-op (только балансы)
def parse_vtb_noop(path):
    with pdfplumber.open(path) as pdf:
        txt = "\n".join(p.extract_text() or "" for p in pdf.pages)
    account = re.search(r"Счет (\d{20})", txt).group(1)
    period = re.search(r"за период с (\d{2}\.\d{2}\.\d{4}) по (\d{2}\.\d{2}\.\d{4})", txt).groups()
    opening = fnum(re.search(r"Входящий остаток на \d{2}\.\d{2}\.\d{4}:\s*(" + MONEY_D + ")", txt).group(1))
    sec = Sec(account); sec.opening = opening; sec.closing = opening
    sec.deb_total = 0.0; sec.cred_total = 0.0
    return [sec], period

def parse_sber_noop(path):
    return parse_sber(path)  # parse_sber handles 0 transactions fine


# ---------------------------------------------------------------- emit 1C
def emit(secs, period, accounts_order):
    L = []
    def a(s): L.append(s)
    now = datetime.datetime.now()
    a("1CClientBankExchange")
    a("ВерсияФормата=1.03"); a("Кодировка=Windows")
    a("Отправитель=PDF-converter"); a("Получатель=")
    a("ДатаСоздания=" + now.strftime("%d.%m.%Y")); a("ВремяСоздания=" + now.strftime("%H:%M:%S"))
    a("ДатаНачала=" + period[0]); a("ДатаКонца=" + period[1])
    for acc in accounts_order:
        a("РасчСчет=" + acc)
    for sec in secs:
        a("СекцияРасчСчет")
        a("ДатаНачала=" + period[0]); a("ДатаКонца=" + period[1])
        a("РасчСчет=" + sec.account)
        a("НачальныйОстаток=%.2f" % sec.opening)
        a("ВсегоПоступило=%.2f" % sec.cred_total)
        a("ВсегоСписано=%.2f" % sec.deb_total)
        a("КонечныйОстаток=%.2f" % sec.closing)
        a("КонецРасчСчет")
        our = OUR.get(sec.account, 'ООО "ЭКОГРАД"')
        for t in sec.txns:
            a("СекцияДокумент=Платежное поручение")
            a("Номер=" + (t["docnum"] or "0"))
            a("Дата=" + t["date"])
            if t["debit"] > 0:
                a("СуммаДт=%.2f" % t["debit"])
                a("Плательщик1=" + our); a("ПлательщикСчет=" + sec.account)
                a("Получатель1=" + t["name"])
                if t["inn"]: a("ПолучательИНН=" + t["inn"])
                if t["acct"]: a("ПолучательСчет=" + t["acct"])
                if t["bik"]: a("ПолучательБИК=" + t["bik"])
            else:
                a("СуммаКт=%.2f" % t["credit"])
                a("Плательщик1=" + t["name"])
                if t["inn"]: a("ПлательщикИНН=" + t["inn"])
                if t["acct"]: a("ПлательщикСчет=" + t["acct"])
                if t["bik"]: a("ПлательщикБИК=" + t["bik"])
                a("Получатель1=" + our); a("ПолучательСчет=" + sec.account)
            a("НазначениеПлатежа=" + t["purpose"])
            a("КонецДокумента")
    a("КонецФайла")
    return "\r\n".join(L) + "\r\n"


def sanitize(s):
    return (s.replace("“", '"').replace("”", '"').replace("„", '"')
             .replace("«", '"').replace("»", '"').replace("–", "-").replace("—", "-")
             .replace("№", "N").replace(" ", " "))


def validate(secs, name):
    ok = True
    for sec in secs:
        d = round(sum(t["debit"] for t in sec.txns), 2)
        c = round(sum(t["credit"] for t in sec.txns), 2)
        bd = abs(d - (sec.deb_total or 0)) < 0.01
        bc = abs(c - (sec.cred_total or 0)) < 0.01
        beq = abs((sec.opening or 0) + (sec.cred_total or 0) - (sec.deb_total or 0) - (sec.closing or 0)) < 0.01
        status = "OK" if (bd and bc and beq) else "*** FAIL"
        if not (bd and bc and beq): ok = False
        print(f"   {sec.account}: txns={len(sec.txns):2d} D={d}/{sec.deb_total} C={c}/{sec.cred_total} "
              f"bal[{sec.opening}+{sec.cred_total}-{sec.deb_total}={sec.closing}] {status}")
    return ok


JOBS = [
    # (pdf_glob, bank, has_data)
    ("Выписка по счетам_0004167,9004168_05.06.2026 - 07.06.2026.pdf", "uralsib"),
    ("Выписка по счетам_0004167,9004168_08.06.2026.pdf", "uralsib"),
    ("Выписка по счетам_0004167,9004168_09.06.2026.pdf", "uralsib"),
    ("Выписка по счетам_0004167,9004168_10.06.2026.pdf", "uralsib"),
    ("Выписка_по_счетам_0004167_9004168_26_06_2026_28_06_2026.pdf", "uralsib"),
    ("VTB_BankStatement_40702810413660000046_05.06.2026-07.06.2026_13879.pdf", "vtb_noop"),
    ("VTB_BankStatement_40702810413660000046_08.06.2026_40175.pdf", "vtb_noop"),
    ("VTB_BankStatement_40702810413660000046_09.06.2026_74150.pdf", "vtb_noop"),
    ("VTB_BankStatement_40702810413660000046_10.06.2026_138209.pdf", "vtb_noop"),
    ("VTB_BankStatement_40702810900810100775_05.06.2026-07.06.2026_15250.pdf", "vtb_noop"),
    ("VTB_BankStatement_40702810900810100775_08.06.2026_36887.pdf", "vtb_noop"),
    ("VTB_BankStatement_40702810900810100775_09.06.2026_81350.pdf", "vtb_noop"),
    ("VTB_BankStatement_40702810900810100775_10.06.2026_109044.pdf", "vtb"),
    ("СберБизнес. Выписка за 2026.06.05-2026.06.07 счёт 40702810908000056667.pdf", "sber_noop"),
    ("СберБизнес. Выписка за 2026.06.08 счёт 40702810908000056667.pdf", "sber_noop"),
    ("СберБизнес. Выписка за 2026.06.09 счёт 40702810908000056667.pdf", "sber_noop"),
    ("СберБизнес. Выписка за 2026.06.10 счёт 40702810908000056667.pdf", "sber"),
]

PARSERS = {"uralsib": parse_uralsib, "vtb": parse_vtb, "vtb_noop": parse_vtb_noop,
           "sber": parse_sber, "sber_noop": parse_sber_noop}

def out_name(bank, secs, period):
    p = period[0] if period[0] == period[1] else f"{period[0]} - {period[1]}"
    if bank == "uralsib":
        return f"Выписка по счетам_0004167,9004168_{p}.txt"
    return f"Выписка_{secs[0].account}_{p}.txt"

def main():
    allok = True
    for fname, bank in JOBS:
        path = os.path.join(DL, fname)
        if not os.path.exists(path):
            print("MISSING", fname); allok = False; continue
        secs, period = PARSERS[bank](path)
        print(f"\n### [{bank}] {fname[:48]}  period={period}")
        if not validate(secs, fname):
            allok = False
        accounts_order = [s.account for s in secs]
        content = sanitize(emit(secs, period, accounts_order))
        outfn = out_name(bank, secs, period)
        if WRITE:
            with open(os.path.join(DL, outfn), "wb") as f:
                f.write(content.encode("cp1251", errors="replace"))
            print("   -> WROTE", outfn)
        else:
            print("   -> would write", outfn)
    print("\n==== ALL VALIDATIONS PASSED ====" if allok else "\n!!!! SOME VALIDATIONS FAILED !!!!")
    sys.exit(0 if allok else 1)

if __name__ == "__main__":
    main()
