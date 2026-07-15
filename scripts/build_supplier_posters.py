# -*- coding: utf-8 -*-
"""Персональные брендовые постеры «ЗАКУПАЕМ ВТОРСЫРЬЁ» по каждому направлению,
с реальными ценами этого направления из «формирование цен (с оплатой).xlsx»."""
import os, re, sys, openpyxl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_price_poster import generate, save

DL = os.path.expanduser("~/Downloads")
DATE = "14.07.2026"
SRC = os.path.join(DL, f"формирование цен (с оплатой) {DATE}.xlsx")
FOLDER = os.path.join(DL, f"Прайс цен {DATE}")
os.makedirs(FOLDER, exist_ok=True)

def npb(s): return re.sub(r'\s+', ' ', (str(s) or '').strip().lower().replace('ё', 'е'))
def pnum(s):
    if s is None: return None
    if isinstance(s, (int, float)): return float(s)
    try: return float(str(s).replace(',', '.'))
    except: return None

PAPER = {"картон", "тюк картон", "архив", "книга", "газета"}
NONDS_SHEETS = {"база орел", "база кварцова"}  # базы — все позиции без НДС
# позиция постера -> сырьё в листе направления
POS2SYR = {
    "Картон": "картон", "Архив": "архив", "Книга": "книга",
    "ПВД": "пвд", "ПВД цвет": "пвд цвет", "Стрейч": "стрейч", "Стрейч цвет": "стрейч цвет",
    "ПНД канистра": "канистра", "ПНД канистра хим": "канистра хим",
    "ПЭТ бутылка": "пэт бутылка", "ПП ящик": "ящик рр",
    "Биг-бег 2х стропный": "биг-беги 2", "Биг-бег 4х стропный": "биг-беги 4",
}

def safe(n): return re.sub(r'[\\/:*?"<>|]', ' ', n).strip()[:60]

wb = openpyxl.load_workbook(SRC, data_only=True)
count = 0
for sh in wb.sheetnames:
    ws = wb[sh]
    name = str(ws.cell(2, 2).value or sh).strip()
    contact = str(ws.cell(2, 6).value or "").strip()
    if contact == "—": contact = ""
    if npb(sh) in ("аня", "анна"): contact = ""   # Аня — менеджер; её постер без имени: «Здравствуйте!»
    # цены по сырью этого направления
    bysyr = {}
    for r in range(7, ws.max_row + 1):
        syr = ws.cell(r, 1).value
        if not syr or not str(syr).strip(): continue
        tr = pnum(ws.cell(r, 4).value)   # транзит теперь D (после добавления «Срок» в C)
        if tr is None: continue
        mar = pnum(ws.cell(r, 5).value) or 0; dl = pnum(ws.cell(r, 6).value) or 0
        ves = pnum(ws.cell(r, 7).value); log = pnum(ws.cell(r, 8).value)
        exp = pnum(ws.cell(r, 10).value) or 0
        srok = pnum(ws.cell(r, 3).value)   # срок теперь C
        lpk = (log / ves) if (log and ves) else 0
        bez = round(tr - mar - dl - lpk - exp, 2)
        snds = None if (npb(syr) in PAPER or npb(sh) in NONDS_SHEETS) else round(bez * 1.22, 2)
        factor = (1 - 0.36 / 365 * srok) if srok else 1.0
        # факт = база × (1−%) (оплата сразу, скидка за ранний платёж); пост = база (оплата по сроку)
        fakt_bez = round(bez * factor, 2)
        fakt_snds = round(snds * factor, 2) if snds is not None else None
        post_bez = bez
        post_snds = snds
        bysyr[npb(syr)] = (bez, snds, fakt_bez, fakt_snds, post_bez, post_snds)
    if not bysyr: continue
    # маппинг в позиции постера
    prices = {pos: bysyr.get(npb(syr), (None, None, None, None, None, None)) for pos, syr in POS2SYR.items()}
    # базы — только цена без НДС; остальные — 6 колонок (вкл. факт/пост без НДС)
    if npb(sh) in NONDS_SHEETS:
        pcols = [(0, "ЦЕНА", "без НДС")]
    else:
        # верх — факт/пост оплата, низ — НДС
        pcols = [(2, "ФАКТ ОПЛАТА", "без НДС"), (3, "ФАКТ ОПЛАТА", "с НДС"),
                 (4, "ПОСТ ОПЛАТА", "без НДС"), (5, "ПОСТ ОПЛАТА", "с НДС")]
    img = generate(company=name, contact=(contact or None), prices=prices, date=DATE, price_cols=pcols)
    save(img, os.path.join(FOLDER, safe(name)))
    count += 1

print(f"Папка: {FOLDER}")
print(f"Персональных постеров: {count}")
