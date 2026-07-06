#!/usr/bin/env python3
"""Сводная книга: все дневные отчёты ЭКОГРАД в одном .xlsx, каждый — отдельным листом.
Кроме тоннажа и отгрузок. Копирует значения + стили + объединения + размеры + логотипы.
Запуск: python3 scripts/build_combined_report_xlsx.py [YYYY-MM-DD|DD]
"""
import os, re, sys, copy, glob
import openpyxl
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as XLImage

home = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.abspath(__file__))
DL = home + "/Downloads"
LOGO = os.path.join(ROOT, "..", "price-analytics", "logo", "ecograd-full.png")

AS_OF = "2026-06-29"
if len(sys.argv) > 1 and sys.argv[1].strip():
    a = sys.argv[1].strip()
    AS_OF = a if re.match(r"\d{4}-\d{2}-\d{2}$", a) else f"2026-06-{int(a):02d}"
_d, _m, _y = AS_OF[8:], AS_OF[5:7], AS_OF[:4]
OUT = f"{DL}/Сводный отчёт ЭКОГРАД — {_d}.{_m}.{_y}.xlsx"

# (паттерн имени файла, имя листа) — порядок = порядок листов в книге
SOURCES = [
    ("Общий отчёт ЭКОГРАД",                "Общий"),
    ("Ежедневный отчёт по покупателям",    "Покупатели"),
    ("Долги менеджера Транзит",            "Транзит"),
    ("Долги по услугам и аренде",          "Услуги и аренда"),
    ("Кому мы должны перевозки",           "Перевозки"),
    ("Долги менеджера городского сбора",   "Городской сбор"),
]

def newest(pat):
    cands = [f for f in glob.glob(f"{DL}/*.xlsx")
             if pat.lower() in os.path.basename(f).lower() and "~$" not in os.path.basename(f)
             and "Сводный отчёт" not in os.path.basename(f)]
    return max(cands, key=os.path.getmtime) if cands else None

def safe_title(t, used):
    t = re.sub(r'[:\\/?*\[\]]', " ", t)[:31].strip()
    base, i = t, 2
    while t in used:
        suf = f" {i}"; t = base[:31 - len(suf)] + suf; i += 1
    used.add(t); return t

def copy_sheet(src, dst):
    # объединения
    for mc in list(src.merged_cells.ranges):
        dst.merge_cells(str(mc))
    # ячейки: значения + стили (включая пустые со стилем — баннеры/заливки)
    for row in src.iter_rows():
        for c in row:
            d = dst.cell(row=c.row, column=c.column, value=c.value)
            if c.has_style:
                d.font = copy.copy(c.font)
                d.fill = copy.copy(c.fill)
                d.border = copy.copy(c.border)
                d.alignment = copy.copy(c.alignment)
                d.number_format = c.number_format
                d.protection = copy.copy(c.protection)
    # ширины колонок
    for col, dim in src.column_dimensions.items():
        if dim.width:
            dst.column_dimensions[col].width = dim.width
    # высоты строк
    for r, dim in src.row_dimensions.items():
        if dim.height:
            dst.row_dimensions[r].height = dim.height
    # настройки листа
    dst.sheet_view.showGridLines = src.sheet_view.showGridLines
    if src.freeze_panes:
        dst.freeze_panes = src.freeze_panes
    # логотип: вставляем заново фиксированного размера (копия теряет масштаб → 1600×1653)
    if getattr(src, "_images", []) and os.path.exists(LOGO):
        try:
            lg = XLImage(LOGO); lg.height = 46; lg.width = 44
            dst.add_image(lg, "A1")
        except Exception:
            pass

wb = openpyxl.Workbook()
wb.remove(wb.active)
used = set()
loaded = []
for pat, sheet in SOURCES:
    f = newest(re.compile(re.escape(pat)).pattern)
    f = newest(pat)
    if not f:
        print(f"  ⚠ не найден: {pat}"); continue
    src_wb = openpyxl.load_workbook(f)
    srcs = src_wb.worksheets
    for i, sws in enumerate(srcs):
        # многолистовой отчёт (покупатели) — добавляем все листы с понятным именем
        name = sheet if len(srcs) == 1 else f"{sheet} · {sws.title}"
        title = safe_title(name, used)
        dst = wb.create_sheet(title)
        copy_sheet(sws, dst)
    loaded.append((os.path.basename(f), len(srcs)))

wb.save(OUT)
print("OK:", os.path.basename(OUT), f"| листов: {len(wb.worksheets)}")
for n, k in loaded:
    print(f"   ← {n}" + (f" ({k} л.)" if k > 1 else ""))

# копия в папку месяца
import shutil
MNOM = ["","январь","февраль","март","апрель","май","июнь","июль","август","сентябрь","октябрь","ноябрь","декабрь"]
DAILY = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[int(_m)]}")
os.makedirs(DAILY, exist_ok=True); shutil.copy2(OUT, os.path.join(DAILY, os.path.basename(OUT)))
print("копия ->", DAILY)
