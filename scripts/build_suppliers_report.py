# -*- coding: utf-8 -*-
"""Отчёт отгрузок ПО ПОСТАВЩИКАМ: тоннаж, сумма, динамика + графики (нативные Excel)."""
import sys, openpyxl
from datetime import datetime
from collections import defaultdict, OrderedDict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, LineChart, Reference, Series
from openpyxl.utils import get_column_letter

SRC = "/Users/mac/Downloads/срез.отчет  Транзит за июнь  2026.xlsx"
SHEET = "Отгрузки"
DAY_FROM, DAY_TO = 1, 17
OUT = "/Users/mac/Downloads/Отгрузки по поставщикам.xlsx"

# индексы колонок в листе Отгрузки
C_DATE, C_SUP, C_MASS, C_SUMBUY = 0, 5, 9, 11

# ---- читаем и агрегируем ----
wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
ws = wb[SHEET]
rows = list(ws.iter_rows(values_only=True))[2:]

def num(x):
    if x is None: return 0.0
    if isinstance(x,(int,float)): return float(x)
    s=str(x).replace("\xa0"," ").replace(" ","").replace("₽","").replace(",",".")
    try: return float(s)
    except: return 0.0

sup_mass=defaultdict(float); sup_sum=defaultdict(float)
day_mass=defaultdict(float); day_sum=defaultdict(float); day_trips=defaultdict(int)
dates=[]
for r in rows:
    d=r[C_DATE]
    if not isinstance(d,datetime): continue
    if not (DAY_FROM<=d.day<=DAY_TO): continue
    sup=(r[C_SUP] or "—").strip()
    m=num(r[C_MASS]); s=num(r[C_SUMBUY])
    sup_mass[sup]+=m; sup_sum[sup]+=s
    key=d.date(); day_mass[key]+=m; day_sum[key]+=s; day_trips[key]+=1
    dates.append(d)

period=f"{min(dates):%d.%m.%Y} – {max(dates):%d.%m.%Y}"
mon_ru={1:'января',2:'февраля',3:'марта',4:'апреля',5:'мая',6:'июня'}
print("период данных:", period, "| поставщиков:", len(sup_mass))

# ---- стили ----
GREEN="1B6B3F"; LIGHT="EAF6EE"; HEADBG="1B6B3F"
thin=Side(style="thin", color="CFE3D6")
border=Border(left=thin,right=thin,top=thin,bottom=thin)
def style_header(cell):
    cell.font=Font(bold=True,color="FFFFFF",size=11); cell.fill=PatternFill("solid",fgColor=HEADBG)
    cell.alignment=Alignment(horizontal="center",vertical="center"); cell.border=border
def title(ws,text,sub,span):
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=span)
    c=ws.cell(1,1,text); c.font=Font(bold=True,size=16,color=GREEN); c.alignment=Alignment(horizontal="center")
    ws.merge_cells(start_row=2,start_column=1,end_row=2,end_column=span)
    c2=ws.cell(2,1,sub); c2.font=Font(italic=True,size=10,color="666666"); c2.alignment=Alignment(horizontal="center")

owb=openpyxl.Workbook()

# ============ ЛИСТ 1: ПО ПОСТАВЩИКАМ ============
ws1=owb.active; ws1.title="По поставщикам"
title(ws1, "ОТГРУЗКИ ПО ПОСТАВЩИКАМ", f"ООО «Экоград» · период {period}", 5)
hdr=["Поставщик","Тоннаж, т","Сумма закупки, ₽","Доля по сумме, %","Ср. цена, ₽/кг"]
for j,h in enumerate(hdr,1): style_header(ws1.cell(4,j,h))
total_sum=sum(sup_sum.values()); total_mass=sum(sup_mass.values())
order=sorted(sup_mass.keys(), key=lambda s:-sup_sum[s])
r=5
for sup in order:
    mass_t=sup_mass[sup]/1000; s=sup_sum[sup]
    share=s/total_sum*100 if total_sum else 0
    price=s/sup_mass[sup] if sup_mass[sup] else 0
    ws1.cell(r,1,sup).border=border
    ws1.cell(r,2,round(mass_t,3)).border=border
    ws1.cell(r,3,round(s,2)).border=border
    ws1.cell(r,4,round(share,1)).border=border
    ws1.cell(r,5,round(price,2)).border=border
    if r%2==0:
        for j in range(1,6): ws1.cell(r,j).fill=PatternFill("solid",fgColor="F5FAF6")
    r+=1
# ИТОГО
ws1.cell(r,1,"ИТОГО").font=Font(bold=True)
ws1.cell(r,2,round(total_mass/1000,3)).font=Font(bold=True)
ws1.cell(r,3,round(total_sum,2)).font=Font(bold=True)
ws1.cell(r,4,100).font=Font(bold=True)
ws1.cell(r,5,round(total_sum/total_mass,2) if total_mass else 0).font=Font(bold=True)
for j in range(1,6):
    ws1.cell(r,j).border=border; ws1.cell(r,j).fill=PatternFill("solid",fgColor="DDF0E4")
last=r
# форматы
for rr in range(5,last+1):
    ws1.cell(rr,2).number_format='#,##0.000'
    ws1.cell(rr,3).number_format='#,##0 ₽'
    ws1.cell(rr,4).number_format='0.0"%"'
    ws1.cell(rr,5).number_format='0.00'
ws1.column_dimensions['A'].width=34
for col in "BCDE": ws1.column_dimensions[col].width=18

# bar chart: топ поставщиков по сумме
bar=BarChart(); bar.type="bar"; bar.title="Топ поставщиков по сумме закупки, ₽"
ntop=min(10,len(order))
data=Reference(ws1,min_col=3,min_row=4,max_row=4+ntop)
cats=Reference(ws1,min_col=1,min_row=5,max_row=4+ntop)
bar.add_data(data,titles_from_data=True); bar.set_categories(cats)
bar.height=10; bar.width=20; bar.legend=None
ws1.add_chart(bar,"G4")

# ============ ЛИСТ 2: ДИНАМИКА ПО ДНЯМ ============
ws2=owb.create_sheet("Динамика по дням")
title(ws2,"ДИНАМИКА ОТГРУЗОК ПО ДНЯМ", f"ООО «Экоград» · {period}", 5)
for j,h in enumerate(["Дата","Рейсов","Тоннаж, т","Сумма, ₽","Накопительно, ₽"],1):
    style_header(ws2.cell(4,j,h))
r=5; cum=0
for day in sorted(day_mass.keys()):
    cum+=day_sum[day]
    ws2.cell(r,1,f"{day:%d.%m}").border=border
    ws2.cell(r,2,day_trips[day]).border=border
    ws2.cell(r,3,round(day_mass[day]/1000,3)).border=border
    ws2.cell(r,4,round(day_sum[day],2)).border=border
    ws2.cell(r,5,round(cum,2)).border=border
    r+=1
lastd=r-1
for rr in range(5,lastd+1):
    ws2.cell(rr,3).number_format='#,##0.000'
    ws2.cell(rr,4).number_format='#,##0 ₽'
    ws2.cell(rr,5).number_format='#,##0 ₽'
ws2.column_dimensions['A'].width=12
for col in "BCDE": ws2.column_dimensions[col].width=18

# line chart: тоннаж по дням + накопительная сумма (2 оси)
line=LineChart(); line.title="Динамика отгрузок по дням"
line.style=12; line.height=10; line.width=22
tdata=Reference(ws2,min_col=3,min_row=4,max_row=lastd)  # тоннаж
line.add_data(tdata,titles_from_data=True)
cats=Reference(ws2,min_col=1,min_row=5,max_row=lastd)
line.set_categories(cats)
line.y_axis.title="Тоннаж, т"
# вторая ось — накопительная сумма
line2=LineChart()
cdata=Reference(ws2,min_col=5,min_row=4,max_row=lastd)
line2.add_data(cdata,titles_from_data=True)
line2.y_axis.axId=200; line2.y_axis.title="Накопительно, ₽"
line2.y_axis.crosses="max"
line+=line2
ws2.add_chart(line,"G4")

owb.save(OUT)
print("Сохранено:", OUT)
