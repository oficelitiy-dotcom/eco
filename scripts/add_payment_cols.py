# -*- coding: utf-8 -*-
"""Добавляет в 'формирование цен' столбцы: Срок оплаты, Факт оплата, Пост оплата.
Пост = Факт × (1 − 0,36/365 × срок_дней). Факт = итоговая цена (с НДС если есть, иначе без НДС)."""
import shutil, openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

SRC="/Users/mac/Downloads/формирование цен.xlsx"
OUT="/Users/mac/Downloads/формирование цен (с оплатой).xlsx"
shutil.copy(SRC,OUT)

# срок оплаты по 'заводу' (из справочника покупателей)
ZMAP={"ббф":30,"бумкарт":5,"дпл-полимер":10,"ип фиалкаускас":5,"кастор-к":5,
      "л-пак":5,"пролетарий":7,"рустара":30,"техинвест":30,"технопласт":5,"экопласт":None}
RATE=0.36  # годовая стоимость денег

wb=openpyxl.load_workbook(OUT)   # с формулами
HEADFILL=PatternFill("solid",fgColor="DDF0E4")
for sh in wb.sheetnames:
    ws=wb[sh]
    # найти заголовок и нужные колонки
    hi=None
    for i,row in enumerate(ws.iter_rows(values_only=True),1):
        if row and any(c and "цена от офиса" in str(c).lower() for c in row): hi=i; break
    if hi is None: continue
    hdr=[ws.cell(hi,j).value for j in range(1,ws.max_column+1)]
    def col(name):
        for j,c in enumerate(hdr,1):
            if c and name.lower() in str(c).lower(): return j
        return None
    c_zav=col("завод")
    bases=[j for j,c in enumerate(hdr,1) if c and "итоговая цена" in str(c).lower() and "с нд" not in str(c).lower()]
    snds=[j for j,c in enumerate(hdr,1) if c and "итоговая цена" in str(c).lower() and "с нд" in str(c).lower()]
    c_bez=bases[0] if bases else None
    c_snds=snds[0] if snds else None
    if c_bez is None: continue
    last=max(j for j,c in enumerate(hdr,1) if c) if any(hdr) else ws.max_column
    c_srok=last+1; c_fakt=last+2; c_post=last+3
    L_bez=get_column_letter(c_bez)
    L_snds=get_column_letter(c_snds) if c_snds else None
    L_srok=get_column_letter(c_srok); L_fakt=get_column_letter(c_fakt)
    # заголовки
    for cc,txt in [(c_srok,"Срок оплаты, дн"),(c_fakt,"Факт оплата (сразу), ₽"),(c_post,"Пост оплата (отсрочка), ₽")]:
        cell=ws.cell(hi,cc,txt); cell.font=Font(bold=True); cell.fill=HEADFILL
        cell.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
        ws.column_dimensions[get_column_letter(cc)].width=15
    # данные
    r=hi+1
    while r<=ws.max_row:
        syr=ws.cell(r,1).value
        if syr and str(syr).strip():
            zav=str(ws.cell(r,c_zav).value).strip().lower() if (c_zav and ws.cell(r,c_zav).value) else ""
            srok=ZMAP.get(zav, None)
            if srok is not None: ws.cell(r,c_srok, srok)
            # Факт = с НДС если есть, иначе без НДС
            if L_snds:
                ws.cell(r,c_fakt).value=f"=IF({L_snds}{r}=\"\",{L_bez}{r},{L_snds}{r})"
            else:
                ws.cell(r,c_fakt).value=f"={L_bez}{r}"
            # Пост = Факт × (1 − RATE/365 × срок)  (N() трактует пусто как 0)
            ws.cell(r,c_post).value=f"={L_fakt}{r}*(1-{RATE}/365*N({L_srok}{r}))"
            ws.cell(r,c_fakt).number_format='#,##0.00'
            ws.cell(r,c_post).number_format='#,##0.00'
        r+=1

wb.save(OUT)
print("Сохранено:", OUT)
print("Формула пост-оплаты: Факт × (1 − 0,36/365 × срок)")
