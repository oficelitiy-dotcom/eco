# -*- coding: utf-8 -*-
"""Папка с прайсом: Excel-расчёт + 19 PDF (по поставщику-направлению, цены закупки)."""
import os, re, shutil, openpyxl
from PIL import Image, ImageDraw, ImageFont

DL=os.path.expanduser("~/Downloads")
SRC=os.path.join(DL,"формирование цен (с оплатой).xlsx")
FOLDER=os.path.join(DL,"Прайс цен 30.06.2026")
os.makedirs(FOLDER, exist_ok=True)
LOGO="/Users/mac/Desktop/Логотип Экограда/ecologo.png"
FB="/System/Library/Fonts/Supplemental/Arial Bold.ttf"; FR="/System/Library/Fonts/Supplemental/Arial.ttf"
def fb(s): return ImageFont.truetype(FB,s)
def fr(s): return ImageFont.truetype(FR,s)
GREEN=(33,140,82); DGREEN=(20,96,55); LIGHT=(245,250,246); HEAD=(27,107,63); GRAY=(95,95,95)
DATE="30.06.2026"

def npb(s): return re.sub(r'\s+',' ',(str(s) or '').strip().lower().replace('ё','е'))
def pnum(s):
    if s is None: return None
    if isinstance(s,(int,float)): return float(s)
    try: return float(str(s).replace(',','.'))
    except: return None
# срок по заводу
bw=openpyxl.load_workbook(os.path.join(DL,"Покупатели-поставщики.xlsx"),data_only=True)["Покупатели"]
brows=[list(r) for r in bw.iter_rows(values_only=True) if r and r[0]]
scol=next((i for i,h in enumerate(brows[0]) if h and 'срок' in str(h).lower()), 2) if brows else 2
TERM={}
for r in brows[1:]:
    if str(r[0]).strip()!="Название компании" and scol<len(r) and r[scol] is not None:
        t=pnum(r[scol])
        if t is not None: TERM[npb(r[0])]=t
def srok(z):
    z=npb(z)
    if "экопласт" in z: return 5   # Экопласт — 5 рабочих дней
    for n,d in TERM.items():
        if n and (n in z or z in n): return d
    return None

# 1) копируем Excel в папку
shutil.copy(SRC, os.path.join(FOLDER, "Формирование цен (расчёт).xlsx"))

wb=openpyxl.load_workbook(SRC, data_only=True)
W,H=1240,1640
def safe(n): return re.sub(r'[\\/:*?"<>|]',' ',n).strip()

count=0
for sh in wb.sheetnames:
    ws=wb[sh]
    # инфо из шапки листа
    name=str(ws.cell(1,1).value or sh).replace("ПОСТАВЩИК / НАПРАВЛЕНИЕ:","").replace("ПОСТАВЩИК:","").strip()
    contact=str(ws.cell(2,6).value or "").strip()          # имя контакта
    phone=str(ws.cell(2,10).value or "—"); prinimaet=str(ws.cell(4,2).value or "")
    pay=str(ws.cell(3,2).value or "—")
    # строки цен — считаем из входных колонок (расчётный файл хранит формулы без кэша)
    PAPER={"картон","тюк картон","архив","книга","газета"}
    NONDS_SHEETS={"база орел","база кварцова"}   # базы — все позиции без НДС
    rows=[]
    for r in range(7, ws.max_row+1):
        syr=ws.cell(r,1).value
        if not syr or not str(syr).strip(): continue
        tr=pnum(ws.cell(r,3).value)            # транзит — есть только у ценовых строк (легенда отсекается)
        if tr is None: continue
        zav=ws.cell(r,2).value
        mar=pnum(ws.cell(r,4).value) or 0; dl=pnum(ws.cell(r,5).value) or 0
        ves=pnum(ws.cell(r,6).value); log=pnum(ws.cell(r,7).value)
        exp=pnum(ws.cell(r,9).value) or 0   # доп. расходы ₽/кг
        lpk=(log/ves) if (log and ves) else 0
        bez=round(tr-mar-dl-lpk-exp,2)
        snds=None if (npb(syr) in PAPER or npb(sh) in NONDS_SHEETS) else round(bez*1.22,2)
        fakt = snds if snds is not None else bez
        sd=srok(zav); post = round(fakt*(1-0.36/365*sd),2) if sd else fakt
        rows.append((str(syr).strip(), str(zav or ""), bez, snds, fakt, post))
    if not rows: continue

    img=Image.new("RGB",(W,H),(255,255,255)); d=ImageDraw.Draw(img)
    def ctext(x0,x1,y,t,f,fill):
        w=d.textlength(t,font=f); d.text((x0+(x1-x0-w)/2,y),t,font=f,fill=fill)
    M=60
    # лого + название
    logo=Image.open(LOGO).convert("RGBA"); lh=120; lw=int(logo.size[0]*lh/logo.size[1])
    logo=logo.resize((lw,lh),Image.LANCZOS); img.paste(logo,(M,40),logo)
    d.text((M+lw+30,55),"ООО «ЭКОГРАД»",font=fb(36),fill=DGREEN)
    d.text((M+lw+30,105),"закупка вторсырья · прайс от "+DATE,font=fr(22),fill=GRAY)
    d.rectangle([M,180,W-M,188],fill=GREEN); d.rectangle([M,193,W-M,197],fill=DGREEN)
    # поставщик
    d.rounded_rectangle([M,215,W-M,300],radius=14,fill=GREEN)
    title=f"ПОСТАВЩИК:  {name}" + (f"   ·   {contact}" if contact and contact!="—" else "")
    d.text((M+24,228),title,font=fb(28),fill=(255,255,255))
    d.text((M+24,268),f"тел. {phone}   ·   оплата: {pay}",font=fr(20),fill=(225,245,232))
    # таблица: Сырьё | Завод | без НДС | с НДС | Факт | Пост
    cols=[(M,M+300,"Сырьё","l"),(M+300,M+520,"Завод","l"),
          (M+520,M+680,"Без НДС","c"),(M+680,M+840,"С НДС","c"),
          (M+840,M+1000,"Факт","c"),(M+1000,W-M,"Пост","c")]
    ty=325; rowh=46
    d.rectangle([M,ty,W-M,ty+50],fill=HEAD)
    for a,b,lbl,al in cols:
        if al=="l": d.text((a+14,ty+14),lbl,font=fb(20),fill=(255,255,255))
        else: ctext(a,b,ty+14,lbl,fb(20),(255,255,255))
    y=ty+50
    for i,(syr,zav,bez,snds,fakt,post) in enumerate(rows):
        d.rectangle([M,y,W-M,y+rowh],fill=(255,255,255) if i%2==0 else LIGHT)
        d.text((M+14,y+12),syr,font=fr(22),fill=(30,30,30))
        d.text((M+314,y+12),zav,font=fr(20),fill=(70,70,70))
        for (a,b,_,_),v in zip(cols[2:], [bez,snds,fakt,post]):
            s=(f"{v:.1f}".replace('.',',')) if v is not None else "—"
            ctext(a,b,y+12,s,fb(22) if _=="Факт" else fr(22),(20,20,20))
        y+=rowh
    for a,b,_,_ in cols[1:]: d.line([a,ty,a,y],fill=(210,225,215),width=2)
    d.rectangle([M,ty,W-M,y],outline=(200,218,206),width=2)
    # подвал
    d.text((M,y+20),"Цены закупки с учётом логистики. Факт — оплата сразу, Пост — с отсрочкой по сроку оплаты.",font=fr(18),fill=GRAY)
    d.rounded_rectangle([M,y+60,W-M,y+135],radius=12,fill=DGREEN)
    d.text((M+30,y+78),"Менеджер Кристина · тел. 8 962 139 74 26 · transit32@grad.eco",font=fb(22),fill=(255,255,255))
    d.text((M+30,y+108),"г. Брянск, проспект Московский, д. 106, офис 513",font=fr(18),fill=(220,240,228))

    out=os.path.join(FOLDER, safe(name)[:50]+".pdf")
    img.crop((0,0,W,min(y+160,H))).convert("RGB").save(out,"PDF",resolution=150)
    count+=1

print(f"Папка: {FOLDER}")
print(f"PDF поставщиков: {count} + Excel-расчёт")
