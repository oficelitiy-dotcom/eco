#!/usr/bin/env python3
"""Общий отчёт ЭКОГРАД на дату: сводка по всем дневным отчётам.
НАМ ДОЛЖНЫ (дебиторка) vs МЫ ДОЛЖНЫ (кредиторка) + нетто.
Итоги читаются из последних xlsx каждого отчёта по метке итоговой строки."""
import openpyxl, os, glob, shutil, json, urllib.request
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

home = os.path.expanduser("~")
AS_OF = "2026-07-15"
_d = AS_OF[8:] + "." + AS_OF[5:7] + "." + AS_OF[:4]
OUT = home + f"/Downloads/Общий отчёт ЭКОГРАД — {_d}.xlsx"

def grand(pattern, label_sub):
    """Берём из последнего файла отчёта значение строки, где есть label_sub — первое крупное число."""
    files = glob.glob(home + "/Downloads/" + pattern)
    if not files:
        return None, "файл не найден"
    f = max(files, key=os.path.getmtime)
    wb = openpyxl.load_workbook(f, data_only=True)
    for ws in wb.worksheets:
        for r in ws.iter_rows(values_only=True):
            cells = [c for c in r if c is not None]
            line = " ".join(str(c) for c in cells).lower()
            if label_sub.lower() in line:
                nums = [c for c in cells if isinstance(c, (int, float))]
                if nums:
                    return round(nums[0]), os.path.basename(f)
    return None, os.path.basename(f)

# --- собираем итоги ---
deb_pokup, _ = grand("Ежедневный отчёт по покупателям*.xlsx", "ВСЕГО ДЕБИТОРКА")
_obsh, _     = grand("Ежедневный отчёт по покупателям*.xlsx", "ОБЩАЯ СУММА")
adv = (_obsh - deb_pokup) if (_obsh and deb_pokup) else None   # авансы = ОБЩАЯ − ВСЕГО ДЕБИТОРКА
kred_usl, _  = grand("Долги по услугам и аренде*.xlsx", "ВСЕГО КОМУ МЫ ДОЛЖНЫ")
kred_tranz, _= grand("Долги менеджера Транзит*.xlsx", "ВСЕГО")
kred_gor, _  = grand("Долги менеджера городского сбора*.xlsx", "ВСЕГО ПО ОТЧЁТУ")
kred_perev, _= grand("Кому мы должны перевозки*.xlsx", "ВСЕГО КОМУ МЫ ДОЛЖНЫ ПЕРЕВОЗЧИКАМ")

# Остатки денег на счетах (касса) — кроме кредитных (ВКЛ/овердрафт, счета 45201…) и счёта 68 (…4168)
EXCL_ACC = ("40702810602359004168",)   # счёт …68 — не берём (по запросу)
try:
    _bnk = json.loads(urllib.request.urlopen("http://localhost:3000/api/bank", timeout=20).read())
    acc_bal = round(sum((b.get("closing") or 0) for a, b in _bnk.get("balances", {}).items()
                        if not a.startswith("45201") and a not in EXCL_ACC))
except Exception:
    acc_bal = None

DEB = [("Покупатели — долги, сомнительная, логистика", deb_pokup),
       ("Авансы подразделений", adv),
       ("Остатки на счетах (касса, кроме ВКЛ/овердрафта)", acc_bal)]
KRED = [("Услуги и аренда (+ кредиты, лизинг)", kred_usl),
        ("Менеджер Транзит (долг − аванс)", kred_tranz),
        ("Городской сбор", kred_gor),
        ("Перевозки (перевозчикам)", kred_perev)]
deb_tot = sum(v for _, v in DEB if v)
kred_tot = sum(v for _, v in KRED if v)
net = deb_tot - kred_tot

# --- стили (зелёная тема ЭКОГРАД) ---
G_HEAD, G_DARK, G_LITE = "166534", "14532D", "ECFDF5"
RED, BLUE = "B91C1C", "1D4ED8"
RUB = '#,##0" ₽"'
thin = Side(style="thin", color="D1FAE5"); bd = Border(thin, thin, thin, thin)
MONTHS = ["", "января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
def date_ru(iso): y, m, d = iso.split("-"); return f"{int(d)} {MONTHS[int(m)]} {y} г."

wb = openpyxl.Workbook(); ws = wb.active; ws.title = "Общий отчёт"
ws.sheet_view.showGridLines = False
NC = 3
# баннер
ws.merge_cells("A1:C1")
c = ws.cell(1, 1, "ОБЩИЙ ОТЧЁТ — ООО «ЭКОГРАД»"); c.font = Font(bold=True, size=16, color="FFFFFF")
c.alignment = Alignment(horizontal="center", vertical="center")
for j in range(1, NC + 1): ws.cell(1, j).fill = PatternFill("solid", fgColor=G_HEAD)
ws.row_dimensions[1].height = 32
ws.merge_cells("A2:C2")
c = ws.cell(2, 1, "на утро " + date_ru(AS_OF)); c.font = Font(bold=True, size=12, color=G_DARK)
c.alignment = Alignment(horizontal="center"); ws.row_dimensions[2].height = 20

r = 4
def section(title, rows, color, total_label):
    global r
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
    cc = ws.cell(r, 1, title); cc.font = Font(bold=True, size=12.5, color="FFFFFF")
    cc.alignment = Alignment(horizontal="left", vertical="center")
    for j in range(1, 4): ws.cell(r, j).fill = PatternFill("solid", fgColor=color)
    ws.row_dimensions[r].height = 24; r += 1
    tot = 0
    for i, (name, val) in enumerate(rows):
        a = ws.cell(r, 1, name); a.border = bd; a.font = Font(size=11)
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
        ws.cell(r, 2).border = bd
        v = ws.cell(r, 3, val if val is not None else "—"); v.border = bd
        v.number_format = RUB; v.alignment = Alignment(horizontal="right"); v.font = Font(size=11)
        if i % 2:
            for j in range(1, 4): ws.cell(r, j).fill = PatternFill("solid", fgColor=G_LITE)
        if val: tot += val
        r += 1
    a = ws.cell(r, 1, total_label); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    v = ws.cell(r, 3, tot)
    for cc in (a, ws.cell(r, 2), v):
        cc.fill = PatternFill("solid", fgColor=color); cc.font = Font(bold=True, size=12, color="FFFFFF"); cc.border = bd
    v.number_format = RUB; v.alignment = Alignment(horizontal="right"); a.alignment = Alignment(horizontal="left")
    ws.row_dimensions[r].height = 22; r += 2
    return tot

d_total = section("НАМ ДОЛЖНЫ  (дебиторка)", DEB, G_HEAD, "ИТОГО нам должны")
k_total = section("МЫ ДОЛЖНЫ  (кредиторка)", KRED, "92400E", "ИТОГО мы должны")

# нетто
NET_ADJ = -183136   # убран аванс Исаев 332 830 (счёт Исаева сошёлся в 0 по внутр. учёту 14.07); остался −183 136 (ДПЛ Полимер)
net = d_total - k_total + NET_ADJ
ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
a = ws.cell(r, 1, "НЕТТО  (нам должны − мы должны)")
v = ws.cell(r, 3, net)
for cc in (a, ws.cell(r, 2), v):
    cc.fill = PatternFill("solid", fgColor="111827"); cc.border = bd
    cc.font = Font(bold=True, size=13, color=("4ADE80" if net >= 0 else "F87171"))
v.number_format = '#,##0" ₽"'; v.alignment = Alignment(horizontal="right")
a.font = Font(bold=True, size=13, color="FFFFFF"); a.alignment = Alignment(horizontal="left")
ws.row_dimensions[r].height = 28

for col, w in zip("ABC", [44, 14, 20]): ws.column_dimensions[col].width = w
wb.save(OUT)

# копия в дневную папку (месяц в именительном падеже — как у остальных отчётов)
MNOM = ["", "январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]
DAILY = os.path.join(home, "Desktop", f"Ежедневные отчёты за {MNOM[int(AS_OF[5:7])]}")
os.makedirs(DAILY, exist_ok=True); shutil.copy2(OUT, os.path.join(DAILY, os.path.basename(OUT)))

# дата файла = дате отчёта (для сортировки папки по дате)
_cyc_ts = __import__("time").mktime((int(AS_OF[:4]),int(AS_OF[5:7]),int(AS_OF[8:10]),12,0,0,0,0,-1))
os.utime(os.path.join(DAILY, os.path.basename(OUT)), (_cyc_ts,_cyc_ts))
print("OK:", os.path.basename(OUT))
print(f"  нам должны: {d_total:,} | мы должны: {k_total:,} | нетто: {net:,}".replace(",", " "))
for n, v in DEB + KRED: print(f"    {n}: {v}")
