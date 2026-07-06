# -*- coding: utf-8 -*-
"""Отчёт отгрузок ПО ПОКУПАТЕЛЯМ за 01-17.06.2026: тоннаж, выручка, динамика + графики."""
import openpyxl
from collections import OrderedDict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.utils import get_column_letter

SRC = "/Users/mac/Downloads/Аналитика продаж 01-17.06.2026.xlsx"
DYN = "/Users/mac/Downloads/Отгрузки и динамика 01-17.06.2026.xlsx"
OUT = "/Users/mac/Downloads/Отгрузки по покупателям 01-17.06.2026.xlsx"
PERIOD = "01.06.2026 – 17.06.2026"
FULL_DAYS = [f"{d:02d}.06" for d in range(1,18)]   # все дни 01–17, включая без отгрузок

wb = openpyxl.load_workbook(SRC, data_only=True)
dwb = openpyxl.load_workbook(DYN, data_only=True)

def read_table(sheet, ncols):
    ws = wb[sheet]; out=[]
    for r in ws.iter_rows(values_only=True):
        if r and r[0] not in (None,"") and not str(r[0]).startswith(("ПРОДАЖИ","ДИНАМИКА","ООО","Период")):
            out.append(r[:ncols])
    return out  # включает строку заголовка и ИТОГО

buyers = read_table("По покупателям", 4)      # Покупатель, Вес кг, Выручка, Доля
days   = read_table("Динамика по дням", 5)    # Дата, Рейсов, Вес, Выручка, Накопит
poses  = read_table("По позициям", 6)         # Позиция, Вес, ДоляВес, Выручка, ДоляВыр, Цена

# ---------- стили ----------
GREEN="1B6B3F"
thin=Side(style="thin", color="CFE3D6")
BORDER=Border(left=thin,right=thin,top=thin,bottom=thin)
def head(c):
    c.font=Font(bold=True,color="FFFFFF",size=11); c.fill=PatternFill("solid",fgColor=GREEN)
    c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); c.border=BORDER
def title(ws,text,span):
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=span)
    c=ws.cell(1,1,text); c.font=Font(bold=True,size=16,color=GREEN); c.alignment=Alignment(horizontal="center")
    ws.merge_cells(start_row=2,start_column=1,end_row=2,end_column=span)
    s=ws.cell(2,1,f"ООО «Экоград» · отгрузки за период {PERIOD}")
    s.font=Font(italic=True,size=10,color="666666"); s.alignment=Alignment(horizontal="center")

owb=openpyxl.Workbook()

# ============ ЛИСТ 1: ПО ПОКУПАТЕЛЯМ ============
ws=owb.active; ws.title="По покупателям"
title(ws,"ОТГРУЗКИ ПО ПОКУПАТЕЛЯМ",4)
for j,h in enumerate(["Покупатель","Тоннаж, т","Выручка, ₽","Ср. цена, ₽/кг"],1): head(ws.cell(4,j,h))
r=5
for row in buyers[1:]:                       # пропускаем строку-заголовок исходника
    name,wkg,rev,share = row
    name=str(name); wkg=float(wkg or 0); rev=float(rev or 0)
    price=rev/wkg if wkg else 0
    is_total = name.upper().startswith("ИТОГО")
    ws.cell(r,1,name); ws.cell(r,2,round(wkg/1000,3)); ws.cell(r,3,round(rev,2))
    ws.cell(r,4,round(price,2))
    for j in range(1,5):
        cell=ws.cell(r,j); cell.border=BORDER
        if is_total: cell.font=Font(bold=True); cell.fill=PatternFill("solid",fgColor="DDF0E4")
        elif r%2==0: cell.fill=PatternFill("solid",fgColor="F5FAF6")
    ws.cell(r,2).number_format='#,##0.000'; ws.cell(r,3).number_format='#,##0 ₽'
    ws.cell(r,4).number_format='0.00'
    r+=1
last=r-1
ws.column_dimensions['A'].width=26
for col in "BCD": ws.column_dimensions[col].width=16
# bar chart: выручка по покупателям (без ИТОГО)
bar=BarChart(); bar.type="bar"; bar.title="Выручка по покупателям, ₽"; bar.legend=None
bar.height=9; bar.width=18
data=Reference(ws,min_col=3,min_row=4,max_row=last-1)
cats=Reference(ws,min_col=1,min_row=5,max_row=last-1)
bar.add_data(data,titles_from_data=True); bar.set_categories(cats)
ws.add_chart(bar,"G4")

# ============ ЛИСТ 2: ДИНАМИКА ПРОДАЖ ============
ws2=owb.create_sheet("Динамика продаж")
title(ws2,"ДИНАМИКА ПРОДАЖ ПО ДНЯМ",5)
for j,h in enumerate(["Дата","Рейсов","Тоннаж, т","Выручка, ₽","Накопительно, ₽"],1): head(ws2.cell(4,j,h))
r=5
for row in days[1:]:
    dt,trips,wkg,rev,cum = row
    is_total=str(dt).upper().startswith("ИТОГО")
    ws2.cell(r,1,str(dt)); ws2.cell(r,2,int(trips or 0)); ws2.cell(r,3,round(float(wkg or 0)/1000,3))
    ws2.cell(r,4,round(float(rev or 0),2)); ws2.cell(r,5,round(float(cum or 0),2))
    for j in range(1,6):
        cell=ws2.cell(r,j); cell.border=BORDER
        if is_total: cell.font=Font(bold=True); cell.fill=PatternFill("solid",fgColor="DDF0E4")
        elif r%2==0: cell.fill=PatternFill("solid",fgColor="F5FAF6")
    ws2.cell(r,3).number_format='#,##0.000'; ws2.cell(r,4).number_format='#,##0 ₽'; ws2.cell(r,5).number_format='#,##0 ₽'
    r+=1
last2=r-1; data_last=last2-1   # без ИТОГО для графика
ws2.column_dimensions['A'].width=12
for col in "BCDE": ws2.column_dimensions[col].width=16
# line chart: выручка по дням + накопительно (2 оси)
ln=LineChart(); ln.title="Динамика продаж по дням"; ln.style=12; ln.height=10; ln.width=24
ln.add_data(Reference(ws2,min_col=4,min_row=4,max_row=data_last),titles_from_data=True)
ln.set_categories(Reference(ws2,min_col=1,min_row=5,max_row=data_last))
ln.y_axis.title="Выручка за день, ₽"
ln2=LineChart()
ln2.add_data(Reference(ws2,min_col=5,min_row=4,max_row=data_last),titles_from_data=True)
ln2.y_axis.axId=200; ln2.y_axis.title="Накопительно, ₽"; ln2.y_axis.crosses="max"
ln+=ln2
ws2.add_chart(ln,"G4")

# ============ ЛИСТ 3: ПО ПОЗИЦИЯМ ============
ws3=owb.create_sheet("По позициям")
title(ws3,"ОТГРУЗКИ ПО ВИДАМ СЫРЬЯ",4)
for j,h in enumerate(["Позиция","Тоннаж, т","Выручка, ₽","Ср. цена, ₽/кг"],1): head(ws3.cell(4,j,h))
r=5
for row in poses[1:]:
    pos,wkg,dw,rev,dr,price = row
    is_total=str(pos).upper().startswith("ИТОГО")
    ws3.cell(r,1,str(pos)); ws3.cell(r,2,round(float(wkg or 0)/1000,3)); ws3.cell(r,3,round(float(rev or 0),2))
    ws3.cell(r,4,float(price) if price else 0)
    for j in range(1,5):
        cell=ws3.cell(r,j); cell.border=BORDER
        if is_total: cell.font=Font(bold=True); cell.fill=PatternFill("solid",fgColor="DDF0E4")
        elif r%2==0: cell.fill=PatternFill("solid",fgColor="F5FAF6")
    ws3.cell(r,2).number_format='#,##0.000'; ws3.cell(r,3).number_format='#,##0 ₽'
    ws3.cell(r,4).number_format='0.00'
    r+=1
last3=r-1
ws3.column_dimensions['A'].width=22
for col in "BCD": ws3.column_dimensions[col].width=16
pie=BarChart(); pie.type="bar"; pie.title="Выручка по видам сырья, ₽"; pie.legend=None; pie.height=9; pie.width=18
pie.add_data(Reference(ws3,min_col=3,min_row=4,max_row=last3-1),titles_from_data=True)
pie.set_categories(Reference(ws3,min_col=1,min_row=5,max_row=last3-1))
ws3.add_chart(pie,"G4")

# ============ ЛИСТЫ 4-5: ДИНАМИКА ПО ДНЯМ (сырьё / покупатели) ============
def parse_dyn(sheet):
    ws=dwb[sheet]; rows=list(ws.iter_rows(values_only=True))
    hi=next(i for i,r in enumerate(rows) if r and str(r[0]).startswith("Позиция"))
    hdr=rows[hi]; days=[]
    for j in range(1,len(hdr)):
        v=hdr[j]
        if v is None or str(v).startswith(("Итого","Тренд")): break
        days.append(str(v))
    series=OrderedDict()
    for r in rows[hi+1:]:
        if not r or r[0] in (None,"") or str(r[0]).upper().startswith("ИТОГО"): continue
        series[str(r[0])]={days[k]:(r[1+k] or 0) for k in range(len(days))}
    return series

def add_dynamics(sheet_title, src_sheet, kind):
    series=parse_dyn(src_sheet)
    ws=owb.create_sheet(sheet_title)
    span=1+len(FULL_DAYS)
    title(ws, sheet_title.upper(), span)
    head(ws.cell(4,1,"Покупатель" if kind=='rev' else "Позиция"))
    for j,day in enumerate(FULL_DAYS,2): head(ws.cell(4,j,day))
    r=5
    for name,vals in series.items():
        ws.cell(r,1,name).border=BORDER
        for j,day in enumerate(FULL_DAYS,2):
            v=float(vals.get(day,0) or 0)
            c=ws.cell(r,j, round(v/1000,3) if kind=='mass' else round(v,0)); c.border=BORDER
            c.number_format='#,##0.000' if kind=='mass' else '#,##0'
        if r%2==0:
            for j in range(1,span+1): ws.cell(r,j).fill=PatternFill("solid",fgColor="F5FAF6")
        r+=1
    last=r-1
    ws.column_dimensions['A'].width=20
    for j in range(2,span+1): ws.column_dimensions[get_column_letter(j)].width=8.5
    ch=LineChart(); ch.title=sheet_title; ch.height=11; ch.width=28; ch.style=12
    ch.add_data(Reference(ws,min_col=1,min_row=5,max_col=span,max_row=last),
                titles_from_data=True, from_rows=True)
    ch.set_categories(Reference(ws,min_col=2,min_row=4,max_col=span,max_row=4))
    ch.y_axis.title = "Тоннаж, т" if kind=='mass' else "Выручка, ₽"
    ch.x_axis.title = "Дата"
    ws.add_chart(ch, f"A{last+3}")

add_dynamics("Динамика по сырью", "Динамика по сырью", "mass")
add_dynamics("Динамика по покупателям", "Динамика по покупателям", "rev")

owb.save(OUT)
print("Сохранено:", OUT)
