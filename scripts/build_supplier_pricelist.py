# -*- coding: utf-8 -*-
"""Прайс закупки: лист на каждого поставщика из справочника, только его сырьё
(что принимает). Колонки: НДС/дельта/тоннаж/логистика(₽/кг)/маржа — на формулах."""
import re, openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

SRC = "/Users/mac/Downloads/Покупатели-поставщики.xlsx"
OUT = "/Users/mac/Downloads/Прайс закупки сырья по поставщикам.xlsx"
DATE = "23.06.2026"

# ключевое слово -> наименование сырья
KW = [
    ("картон",   "Картон"),
    ("плёнка",   "Плёнка"), ("пленка", "Плёнка"),
    ("ящик",     "ПП ящик"),
    ("архив",    "Архив"),
    ("бэги",     "Биг-бег"), ("бег", "Биг-бег"),
    ("канистра", "Канистра"),
    ("пэт",      "ПЭТ бутылка"),
    ("книг",     "Книга"),
    ("шпагат",   "ПП шпагат"),
    ("пнд",      "ПНД флакон"),
]
def parse_items(sells):
    if not sells or not str(sells).strip(): return ["Картон"]   # по умолчанию
    s=str(sells).lower()
    out=[]
    for token in re.split(r"[\/,]", s):
        token=token.strip()
        for kw,name in KW:
            if kw in token and name not in out:
                out.append(name); break
    return out or ["Картон"]

# ---------- читаем поставщиков ----------
wb_in=openpyxl.load_workbook(SRC, data_only=True); wsP=wb_in['Поставщики']
rows=list(wsP.iter_rows(values_only=True))
suppliers=[]
for r in rows[2:]:
    if r and r[0] and str(r[0]).strip():
        suppliers.append({"name":str(r[0]).strip(), "contact":r[1] or "",
                          "sells":r[2] or "", "pay":r[3] or "", "phone":r[4] or ""})

# ---------- стили ----------
GREEN="1B6B3F"; DGREEN="14502B"; HEADBG="DDF0E4"; INFOBG="EAF6EE"; YEL="FFFDE7"
thin=Side(style="thin", color="CFE3D6"); BORDER=Border(left=thin,right=thin,top=thin,bottom=thin)
def fmt_phone(p):
    d=re.sub(r'\D','',str(p or ''))
    if len(d)==11: return f"+7 ({d[1:4]}) {d[4:7]}-{d[7:9]}-{d[9:]}"
    return str(p or '—') if str(p or '').strip() else '—'
def fmt_pay(p):
    s=str(p or '').strip().lower()
    return {'безнал':'безнал','нал':'нал','нал/безнал':'нал/безнал','both':'нал/безнал','cash':'нал','bank':'безнал'}.get(s, str(p or '—') if str(p or '').strip() else '—')
COLS=["Наименование сырья","Закупка без НДС, ₽/кг","НДС 20%, ₽/кг","Закупка с НДС, ₽/кг",
      "Цена продажи, ₽/кг","Дельта, ₽/кг","Тоннаж, кг","Логистика рейс, ₽",
      "Логистика, ₽/кг","Маржа, ₽/кг"]
NCOL=len(COLS); INPUT_COLS={2,5,7,8}
def safe(name): return re.sub(r'[\[\]\:\*\?\/\\]',' ',name)[:31]

wb=openpyxl.Workbook(); wb.remove(wb.active)
used=set()
for sp in suppliers:
    title=safe(sp["name"]);
    if title in used: title=safe(sp["name"][:28]+"_2")
    used.add(title)
    ws=wb.create_sheet(title=title)
    # ── ШАПКА: полная информация о поставщике ──
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=NCOL)
    c=ws.cell(1,1,f"ПОСТАВЩИК:  {sp['name']}")
    c.font=Font(bold=True,size=14,color="FFFFFF"); c.fill=PatternFill("solid",fgColor=GREEN)
    c.alignment=Alignment(horizontal="left",vertical="center")
    ws.row_dimensions[1].height=24
    def info(r0,c0,label,value,vspan):
        lc=ws.cell(r0,c0,label); lc.font=Font(bold=True,size=10,color=DGREEN)
        lc.fill=PatternFill("solid",fgColor=INFOBG); lc.border=BORDER
        lc.alignment=Alignment(horizontal="right",vertical="center")
        ws.merge_cells(start_row=r0,start_column=c0+1,end_row=r0,end_column=c0+vspan)
        vc=ws.cell(r0,c0+1,value); vc.font=Font(size=10); vc.border=BORDER
        vc.alignment=Alignment(horizontal="left",vertical="center")
        for cc in range(c0+2,c0+1+vspan): ws.cell(r0,cc).border=BORDER
    info(2,1,"Контакт", str(sp['contact']).strip() or "—", 2)
    info(2,4,"Телефон", fmt_phone(sp['phone']), 2)
    info(3,1,"Принимает", str(sp['sells']).strip() or "—", 5)
    info(4,1,"Оплата", fmt_pay(sp['pay']), 2)
    info(4,4,"Дата прайса", DATE, 2)
    HR=6
    for j,h in enumerate(COLS,1):
        cc=ws.cell(HR,j,h); cc.font=Font(bold=True,size=9); cc.fill=PatternFill("solid",fgColor=HEADBG)
        cc.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); cc.border=BORDER
    r=HR+1
    for it in parse_items(sp["sells"]):
        ws.cell(r,1,it)
        ws.cell(r,3).value=f"=B{r}*0.2"
        ws.cell(r,4).value=f"=B{r}+C{r}"
        ws.cell(r,6).value=f"=E{r}-D{r}"
        ws.cell(r,9).value=f"=IFERROR(H{r}/G{r},0)"
        ws.cell(r,10).value=f"=F{r}-I{r}"
        for j in range(1,NCOL+1):
            cell=ws.cell(r,j); cell.border=BORDER
            if j>=2: cell.number_format='#,##0' if j==7 else '#,##0.00'
            if j==9: cell.number_format='#,##0.0000'
            if j in INPUT_COLS: cell.fill=PatternFill("solid",fgColor=YEL)
            if j==10: cell.font=Font(bold=True)
        r+=1
    ws.column_dimensions['A'].width=22
    for col in "BCDEFGHIJ": ws.column_dimensions[col].width=14
    ws.freeze_panes=f"A{HR+1}"
    ws.cell(r+1,1,"Жёлтые ячейки — ввод (закупка, продажа, тоннаж, логистика рейса). Остальное считается само.").font=Font(italic=True,size=8,color="888888")

wb.save(OUT)
print("Сохранено:", OUT, "| листов-поставщиков:", len(suppliers))
for sp in suppliers: print(f"  {sp['name']:28} -> {parse_items(sp['sells'])}")
