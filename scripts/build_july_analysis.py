# -*- coding: utf-8 -*-
"""Сводный анализ подразделений за 1–15 июля 2026 — версия для печати (A4, альбом).
Источники: промежуточные отчёты баз/менеджера + отчёты логистики и транзита из ~/Downloads."""
import openpyxl, os, unicodedata, re
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

DL = "/Users/mac/Downloads"
OUT = f"{DL}/Сводный анализ подразделений 01-15.07.2026.xlsx"
PERIOD = "1–15 июля 2026"

# ================= ДАННЫЕ (извлечены из отчётов, сверены с их собственными балансами) =================
# подразделение: (отгрузка кг, покупка ₽, продажа ₽, итог сделки ₽, расход ₽, баланс ₽)
ROWS = [
    ("Транзит СРКЗ",     None,     11123842.99, 14349204.66, 2247082.30, 126018.66, 2121063.64),
    ("Менеджер Брянск",  262724.7,  2883376.44,  3799931.96,  937413.87, 353991.87,  583422.00),
    ("Логистика",        None,      None,        None,         372049.00,  81007.00,  291042.00),
    ("База Кравцова",     24541.0,   410641.26,   578180.73,  167539.47,  73074.21,   94465.26),
    ("База Шоссейная",     9000.0,   104914.30,    90000.00,  -14914.30,    609.00,  -15523.30),
    ("База Орёл",             0.0,        None,        None,       0.00,  46590.94,  -46590.94),
]

GREEN = "1B6B3F"; LIGHT = "F5FAF6"; TOT = "DDF0E4"; RED = "B03030"
thin = Side(style="thin", color="CFE3D6")
B = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = openpyxl.Workbook()

def setup_print(ws, landscape=True, fit_w=1, fit_h=0):
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = fit_w
    ws.page_setup.fitToHeight = fit_h
    ws.sheet_properties.pageSetUpPr = openpyxl.worksheet.properties.PageSetupProperties(fitToPage=True)
    ws.page_margins = openpyxl.worksheet.page.PageMargins(left=0.4, right=0.4, top=0.5, bottom=0.5)
    ws.print_options.horizontalCentered = True

def title(ws, t, sub, span):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=span)
    c = ws.cell(1, 1, t); c.font = Font(bold=True, size=16, color=GREEN)
    c.alignment = Alignment(horizontal="center")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=span)
    s = ws.cell(2, 1, sub); s.font = Font(italic=True, size=10, color="666666")
    s.alignment = Alignment(horizontal="center")

def hdr(ws, r, cols, widths):
    for j, h in enumerate(cols, 1):
        c = ws.cell(r, j, h); c.font = Font(bold=True, color="FFFFFF", size=10)
        c.fill = PatternFill("solid", fgColor=GREEN)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = B
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.row_dimensions[r].height = 30

# ---------------- ЛИСТ 1: СВОДКА ----------------
ws = wb.active; ws.title = "Сводка"
setup_print(ws)
title(ws, "СВОДНЫЙ АНАЛИЗ ПОДРАЗДЕЛЕНИЙ", f"ООО «Экоград» · {PERIOD} · промежуточные отчёты", 8)
r = 4
hdr(ws, r, ["Подразделение", "Отгрузка, кг", "Покупка, ₽", "Продажа, ₽",
            "Итог сделки, ₽", "Расход, ₽", "Баланс, ₽", "Рент-ть\nк покупке"],
    [22, 13, 15, 15, 15, 13, 15, 11]); r += 1

NF = {2: '#,##0', 3: '#,##0', 4: '#,##0', 5: '#,##0', 6: '#,##0', 7: '#,##0', 8: '0.0%'}
t_deal = t_exp = t_bal = 0.0
for name, kg, buy, sell, deal, exp, bal in ROWS:
    rent = (sell / buy - 1) if (buy and sell) else None
    vals = [name, kg, buy, sell, deal, exp, bal, rent]
    for j, v in enumerate(vals, 1):
        c = ws.cell(r, j, v if v is not None else "—")
        c.border = B
        if r % 2 == 0:
            c.fill = PatternFill("solid", fgColor=LIGHT)
        if j in NF and v is not None:
            c.number_format = NF[j]
        if j in (5, 7, 8) and isinstance(v, (int, float)) and v < 0:
            c.font = Font(color=RED, bold=True)
        if j == 1:
            c.font = Font(bold=True)
    r += 1
    t_deal += deal or 0; t_exp += exp or 0; t_bal += bal or 0

vals = ["ИТОГО (см. оговорку)", None, None, None, t_deal, t_exp, t_bal, None]
for j, v in enumerate(vals, 1):
    c = ws.cell(r, j, v if v is not None else "")
    c.border = B; c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor=TOT)
    if j in NF and v is not None:
        c.number_format = NF[j]
r += 2

note = ("ОГОВОРКА: строку ИТОГО нельзя читать как прибыль компании. Подразделения торгуют друг с другом "
        "(Менеджер Брянск → Транзит, Шоссейная → Кравцова), и эти обороты попадают в отчёты обеих сторон. "
        "Сумма по строкам содержит внутренние передачи дважды. Цифры по каждому подразделению — верные.")
ws.merge_cells(start_row=r, start_column=1, end_row=r + 1, end_column=8)
c = ws.cell(r, 1, note); c.font = Font(italic=True, size=9, color="884400")
c.alignment = Alignment(wrap_text=True, vertical="top")
c.fill = PatternFill("solid", fgColor="FFF8E8"); c.border = B
r += 3

# ---- блок «Главное» ----
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=8)
c = ws.cell(r, 1, "ГЛАВНОЕ"); c.font = Font(bold=True, color="FFFFFF", size=11)
c.fill = PatternFill("solid", fgColor=GREEN); c.border = B
r += 1
KEY = [
    ("Транзит даёт 70% всего заработка", "Баланс 2 121 064 ₽ из ~3 027 878 ₽ по всем подразделениям."),
    ("Шоссейная торгует в убыток", "Все 4 отгрузки биг-бега: закуп 11,66 ₽/кг → отгрузка 10,00 ₽/кг. "
                                    "Убыток 1,66 ₽ на каждом кг, 9 000 кг → −14 914 ₽. Это не разовая сделка, а цена."),
    ("Орёл не отгрузил ничего", "Лист «Отгрузка» пуст: «Данные отсутствуют». Баланс −46 591 ₽ — чистый расход. "
                                 "На складе 13 179 кг готовой продукции (тюк картон 8 554 + тюк архив 4 625)."),
    ("Кравцова — единственная прибыльная база", "Наценка 41%, баланс +94 465 ₽. Отгружено 24 541 кг."),
]
for k, v in KEY:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    c = ws.cell(r, 1, k); c.font = Font(bold=True, size=10); c.border = B
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=8)
    c2 = ws.cell(r, 3, v); c2.font = Font(size=10); c2.border = B
    c2.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[r].height = 30
    r += 1

# ---------------- ЛИСТ 2: КОММЕНТАРИИ ----------------
ws2 = wb.create_sheet("Комментарии")
setup_print(ws2, landscape=False)
title(ws2, "КОММЕНТАРИИ И ЧТО С ЭТИМ ДЕЛАТЬ", f"ООО «Экоград» · {PERIOD}", 2)
ws2.column_dimensions["A"].width = 4
ws2.column_dimensions["B"].width = 108
r = 4
COMMENTS = [
    ("1. Шоссейная: убыток заложен в цену, а не в объём", [
        "Все четыре отгрузки июля — биг-бег по одной цене: закуп 11,66 ₽/кг, отгрузка 10,00 ₽/кг.",
        "Продано 9 000 кг → минус 14 914 ₽. Расходы базы при этом почти нулевые (609 ₽), то есть",
        "убыток создаёт именно сделка, а не содержание базы.",
        "Наращивание объёма здесь ухудшит результат, а не улучшит: каждый следующий килограмм",
        "добавляет 1,66 ₽ убытка. Решение — либо цена отгрузки выше 11,66, либо закуп дешевле 10,00,",
        "либо этот вид продукции не возить вовсе.",
        "На складе Шоссейной при этом лежит биг-бег: 19 326 + 32 828 кг сырья — вопрос, по какой цене",
        "он будет отгружен.",
    ]),
    ("2. Орёл: работает, но не продаёт", [
        "За 1–15 июля — ноль отгрузок («Данные отсутствуют» в отчёте). Баланс −46 591 ₽ — это чистый",
        "расход подразделения без единого рубля выручки.",
        "При этом база не простаивает: за неделю 09–15.07 она спрессовала 5 466 кг и отсортировала 2 993 кг,",
        "а на складе накоплено 13 179 кг готовой продукции (тюк картон 8 554 кг, тюк архив 4 625 кг).",
        "То есть работа идёт в склад. Пока продукция не отгружена, она не приносит денег, но уже",
        "стоила зарплат, топлива и аренды.",
        "Главный вопрос недели: почему готовое не уезжает — нет машины, нет покупателя или нет цены?",
    ]),
    ("3. Транзит — центр прибыли, остальное на его фоне мелко", [
        "Баланс 2 121 064 ₽ при обороте 14,3 млн ₽ продажи против 11,1 млн ₽ покупки (наценка 29%).",
        "Это около 70% всего заработка компании за период.",
        "Логистика внутри транзита — 992 168 ₽, это 31% от его же прибыли. Отдельный отчёт логистики",
        "показывает плюс 291 042 ₽, то есть перевозка сама по себе зарабатывает.",
        "Риск концентрации: если транзит встанет, компания уходит в минус — три базы вместе дают",
        "+32 351 ₽ (94 465 − 15 523 − 46 591), что не покрывает даже расходы Менеджера Брянск.",
    ]),
    ("4. Базы: разброс от +94 до −47 тысяч", [
        "Кравцова: наценка 41%, отгружено 24 541 кг, баланс +94 465 ₽ — единственная работающая база.",
        "Шоссейная: наценка −14%, баланс −15 523 ₽.",
        "Орёл: выручки нет, баланс −46 591 ₽.",
        "Суммарно три базы дают +32 351 ₽ за полмесяца. Это меньше, чем расход одного Орла.",
    ]),
    ("5. Внутренние передачи: почему ИТОГО не равно прибыли компании", [
        "Шоссейная продаёт Кравцовой, Менеджер Брянск продаёт Транзиту. В отчётах такая передача учтена",
        "с обеих сторон: у продавца как продажа, у покупателя как закуп. Поэтому простая сумма по строкам",
        "завышает и оборот, и итог — внутренний оборот считается дважды.",
        "Для настоящей консолидации внутренние передачи надо исключать. Пример из недели 09–15.07:",
        "Кравцова купила 4 000 кг у «поставщика Шоссейная», и эти же 4 000 кг уже стоят у Шоссейной",
        "как её закуп у Менеджера Брянск. Внешний закуп недели — 27 898 кг, а не 31 898 кг.",
        "",
        "Проверено и закрыто: расхождение по картону Орла 15.07 (Сверка 2 674 против 2 274 на листе базы)",
        "— опечатка в Сверке, лист базы верен, отчёты правки не требуют. Дата «Конец периода 30.07»",
        "в отчёте Орла — тоже опечатка, период у всех подразделений одинаковый: 1–15 июля.",
    ]),
    ("6. Про недельный отчёт по базам 09–15.07 (сделан отдельно)", [
        "Он собран и перепроверен: закуп 31 898 кг / 317 527 ₽, прессовка 21 778 кг, сортировка 17 895 кг,",
        "отгрузка 4 285 кг.",
        "Промежуточные отчёты подтверждают главное подозрение по нему: нули отгрузки у Орла и Шоссейной —",
        "это не потеря данных при разборе, а реальность. Орёл действительно не отгружал в июле ничего.",
    ]),
]
for head, lines in COMMENTS:
    ws2.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    c = ws2.cell(r, 1, head); c.font = Font(bold=True, size=11, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor=GREEN); c.border = B
    ws2.row_dimensions[r].height = 20
    r += 1
    for ln in lines:
        c = ws2.cell(r, 2, ln); c.font = Font(size=10)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        r += 1
    r += 1

wb.save(OUT)
print("Сохранено:", OUT)
print(f"итог сделки: {t_deal:,.0f} ₽ · расход: {t_exp:,.0f} ₽ · баланс: {t_bal:,.0f} ₽".replace(",", " "))
