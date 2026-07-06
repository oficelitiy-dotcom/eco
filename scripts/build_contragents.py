# -*- coding: utf-8 -*-
"""Сводная таблица контрагентов Экоград + анализ недостающих данных."""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

SRC="/Users/mac/Downloads/Покупатели-поставщики.xlsx"
OUT="/Users/mac/Downloads/Контрагенты Экоград.xlsx"
GREEN="1B6B3F"; HEADBG="1B6B3F"; MISS="FFD6D6"; LIGHT="F5FAF6"
thin=Side(style="thin",color="CFE3D6"); B=Border(left=thin,right=thin,top=thin,bottom=thin)

wb_in=openpyxl.load_workbook(SRC, data_only=True)
def rows_of(sheet, ncol):
    ws=wb_in[sheet]; out=[]
    for r in ws.iter_rows(values_only=True):
        if r and r[0] and str(r[0]).strip() and str(r[0]).strip() not in ("Название компании",):
            out.append([ (str(c).strip() if c is not None and str(c).strip() else None) for c in (list(r)+[None]*ncol)[:ncol] ])
    return out

buyers=rows_of("Покупатели",7)
supps=rows_of("Поставщики",5)

owb=openpyxl.Workbook()
def header(ws,cols,title):
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(cols))
    c=ws.cell(1,1,title); c.font=Font(bold=True,size=14,color=GREEN); c.alignment=Alignment(horizontal="center")
    for j,h in enumerate(cols,1):
        cc=ws.cell(3,j,h); cc.font=Font(bold=True,color="FFFFFF"); cc.fill=PatternFill("solid",fgColor=HEADBG)
        cc.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); cc.border=B

gaps=[]   # (тип, название, чего не хватает)

# ---------- ПОКУПАТЕЛИ ----------
ws=owb.active; ws.title="Покупатели"
cols=["№","Название компании","ИНН","Срок оплаты","Тип дней","Оплата","Контакт","Телефон"]
header(ws,cols,"ПОКУПАТЕЛИ ООО «ЭКОГРАД»")
r=4
for i,row in enumerate(buyers,1):
    name,inn,srok,typ,pay,who,tel=row
    vals=[i,name,inn,srok,typ,pay,who,tel]
    miss=[]
    if not inn: miss.append("ИНН")
    if not who: miss.append("контакт")
    if not tel: miss.append("телефон")
    if not srok: miss.append("срок оплаты")
    if not pay: miss.append("тип оплаты")
    for j,v in enumerate(vals,1):
        cell=ws.cell(r,j,v if v is not None else ""); cell.border=B
        if j>=3 and v is None: cell.fill=PatternFill("solid",fgColor=MISS)
        elif r%2==0: cell.fill=PatternFill("solid",fgColor=LIGHT)
    if miss: gaps.append(("Покупатель",name,", ".join(miss)))
    r+=1
ws.column_dimensions['A'].width=5; ws.column_dimensions['B'].width=34
for col,w in zip("CDEFGH",[15,12,11,12,18,16]): ws.column_dimensions[col].width=w
ws.freeze_panes="A4"

# ---------- ПОСТАВЩИКИ ----------
ws2=owb.create_sheet("Поставщики")
cols2=["№","Название компании","Контакт","Что принимает","Оплата","Телефон","ИНН","Реквизиты / адрес"]
header(ws2,cols2,"ПОСТАВЩИКИ ООО «ЭКОГРАД»")
r=4
for i,row in enumerate(supps,1):
    name,who,sells,pay,tel=row
    vals=[i,name,who,sells,pay,tel,None,None]   # ИНН и реквизиты отсутствуют в источнике
    miss=[]
    if not who: miss.append("контакт")
    if not sells: miss.append("что принимает")
    if not pay: miss.append("тип оплаты")
    if not tel: miss.append("телефон")
    miss.append("ИНН"); miss.append("реквизиты/адрес")   # их нет ни у кого
    for j,v in enumerate(vals,1):
        cell=ws2.cell(r,j,v if v is not None else ""); cell.border=B
        if j>=3 and v is None: cell.fill=PatternFill("solid",fgColor=MISS)
        elif r%2==0: cell.fill=PatternFill("solid",fgColor=LIGHT)
    gaps.append(("Поставщик",name,", ".join(miss)))
    r+=1
ws2.column_dimensions['A'].width=5; ws2.column_dimensions['B'].width=30
for col,w in zip("CDEFGH",[20,28,14,16,15,22]): ws2.column_dimensions[col].width=w
ws2.freeze_panes="A4"

# ---------- ЧЕГО НЕ ХВАТАЕТ ----------
ws3=owb.create_sheet("Чего не хватает")
header(ws3,["№","Тип","Контрагент","Не хватает данных"],"ЧЕГО НЕ ХВАТАЕТ")
r=4
for i,(typ,name,miss) in enumerate(gaps,1):
    for j,v in enumerate([i,typ,name,miss],1):
        cell=ws3.cell(r,j,v); cell.border=B
        if r%2==0: cell.fill=PatternFill("solid",fgColor=LIGHT)
    r+=1
ws3.column_dimensions['A'].width=5; ws3.column_dimensions['B'].width=13
ws3.column_dimensions['C'].width=34; ws3.column_dimensions['D'].width=50
ws3.freeze_panes="A4"

owb.save(OUT)
print("Сохранено:", OUT)
print(f"покупателей: {len(buyers)} | поставщиков: {len(supps)} | строк с пробелами: {len(gaps)}")
PY_DONE=1
