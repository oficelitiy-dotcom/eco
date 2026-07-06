# -*- coding: utf-8 -*-
"""Делает 'формирование цен (с оплатой)' красивым: стили, рамки, форматы — на всех листах."""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

F="/Users/mac/Downloads/формирование цен (с оплатой).xlsx"
GREEN="1B6B3F"; DGREEN="14502B"; LIGHT="F1F8F3"; ALT="EAF6EE"; AMBER="FFF6DE"
thin=Side(style="thin",color="CFE3D6")
B=Border(left=thin,right=thin,top=thin,bottom=thin)

wb=openpyxl.load_workbook(F)   # формулы сохраняются
for ws in wb.worksheets:
    # заголовок
    hi=None
    for i,row in enumerate(ws.iter_rows(values_only=True),1):
        if row and any(c and "цена от офиса" in str(c).lower() for c in row): hi=i; break
    if hi is None: continue
    ncol=ws.max_column
    hdr=[ws.cell(hi,j).value for j in range(1,ncol+1)]
    # подпись колонки сырья
    if not ws.cell(hi,1).value: ws.cell(hi,1,"Сырьё")
    # классификация форматов
    def fmt_for(h):
        h=str(h).lower() if h else ""
        if "срок" in h: return '0'
        if "вес" in h: return '#,##0'
        if "логистика" in h and "итого" not in h: return '#,##0'
        if any(k in h for k in ("цена","маржа","дельта","итог","факт","пост")): return '#,##0.00'
        return None
    # шапка
    for j in range(1,ncol+1):
        c=ws.cell(hi,j)
        c.font=Font(bold=True,color="FFFFFF",size=10)
        c.fill=PatternFill("solid",fgColor=GREEN)
        c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
        c.border=B
    ws.row_dimensions[hi].height=34
    # данные
    last=hi
    for r in range(hi+1,ws.max_row+1):
        if ws.cell(r,1).value in (None,""): continue
        last=r
        alt = (r-hi)%2==0
        for j in range(1,ncol+1):
            c=ws.cell(r,j); c.border=B
            h=hdr[j-1]
            f=fmt_for(h)
            if f: c.number_format=f
            # подложка
            head=str(h).lower() if h else ""
            if "пост" in head: c.fill=PatternFill("solid",fgColor=AMBER)
            elif "факт" in head or "итог" in head: c.fill=PatternFill("solid",fgColor=ALT)
            elif alt: c.fill=PatternFill("solid",fgColor=LIGHT)
            if j==1: c.font=Font(bold=True,size=10)
            else: c.alignment=Alignment(horizontal="center")
    # ширины
    for j in range(1,ncol+1):
        h=str(hdr[j-1]).lower() if hdr[j-1] else ""
        w=12
        if j==1: w=18
        elif "завод" in h: w=15
        elif "итог" in h or "факт" in h or "пост" in h or "логистика" in h: w=14
        ws.column_dimensions[get_column_letter(j)].width=w
    # закрепить шапку и первый столбец
    ws.freeze_panes=ws.cell(hi+1,2).coordinate
    ws.sheet_view.showGridLines=False

wb.save(F)
print("Готово:", F, "| листов оформлено:", len(wb.sheetnames))
