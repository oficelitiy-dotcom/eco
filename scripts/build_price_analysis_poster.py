# -*- coding: utf-8 -*-
"""Красивый инфографик: анализ формирования цен Экоград (PNG+PDF)."""
import openpyxl
from collections import defaultdict
from PIL import Image, ImageDraw, ImageFont

SRC="/Users/mac/Downloads/формирование цен.xlsx"
OUT_PNG="/Users/mac/Downloads/Анализ_формирования_цен.png"
OUT_PDF="/Users/mac/Downloads/Анализ_формирования_цен.pdf"
LOGO="/Users/mac/Desktop/Логотип Экограда/ecologo.png"
FB="/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FR="/System/Library/Fonts/Supplemental/Arial.ttf"
def fb(s): return ImageFont.truetype(FB,s)
def fr(s): return ImageFont.truetype(FR,s)

# ---------- данные ----------
def num(x):
    if x is None: return None
    if isinstance(x,(int,float)): return float(x)
    s=str(x).replace("\xa0","").replace(" ","").replace(",",".")
    try: return float(s)
    except: return None
def g(r,c): return r[c] if (c is not None and c<len(r)) else None
wb=openpyxl.load_workbook(SRC,data_only=True)
price=defaultdict(list); logi=defaultdict(list); npos=0; nfac=0
for sh in wb.sheetnames:
    rows=[list(r) for r in wb[sh].iter_rows(values_only=True)]
    hi=next((i for i,r in enumerate(rows) if r and any(c and "цена от офиса" in str(c).lower() for c in r)),None)
    if hi is None: continue
    H=rows[hi]
    def col(n): return next((j for j,c in enumerate(H) if c and n.lower() in str(c).lower()),None)
    c_bez=col("без нд");c_lpk=col("итого логистика")
    for r in rows[hi+1:]:
        syr=r[0] if r else None
        if not syr or not str(syr).strip(): continue
        p=str(syr).strip().lower(); bez=num(g(r,c_bez)); lpk=num(g(r,c_lpk))
        npos+=1
        if bez is not None: price[p].append(bez)
        if lpk is not None: logi[p].append(lpk)
price_avg={p:sum(v)/len(v) for p,v in price.items()}
logi_avg={p:sum(v)/len(v) for p,v in logi.items()}
price_sorted=sorted(price_avg.items(),key=lambda x:-x[1])
logi_sorted=sorted(logi_avg.items(),key=lambda x:-x[1])

# ---------- холст ----------
W,H=1240,2280
GREEN=(33,140,82);DGREEN=(20,96,55);LIGHT=(233,246,238);BG=(247,251,248);GRAY=(95,95,95)
AMBER=(214,140,20);LAMBER=(255,243,214)
img=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(img)
d.polygon([(0,0),(360,0),(0,360)],fill=LIGHT); d.polygon([(W,H),(W-360,H),(W,H-360)],fill=LIGHT)
M=70
def ctext(x0,x1,y,t,f,fill):
    w=d.textlength(t,font=f); d.text((x0+(x1-x0-w)/2,y),t,font=f,fill=fill)
def rtext(xr,y,t,f,fill):
    w=d.textlength(t,font=f); d.text((xr-w,y),t,font=f,fill=fill)
def check(x,y,s,col=GREEN):
    d.line([x,y+s*0.55,x+s*0.4,y+s],fill=col,width=6); d.line([x+s*0.4,y+s,x+s,y],fill=col,width=6)

# header
logo=Image.open(LOGO).convert("RGBA"); lh=170; lw=int(logo.size[0]*lh/logo.size[1])
logo=logo.resize((lw,lh),Image.LANCZOS); img.paste(logo,(M,60),logo)
tx=M+lw+40
d.text((tx,78),"АНАЛИЗ ФОРМИРОВАНИЯ ЦЕН",font=fb(46),fill=DGREEN)
d.text((tx,140),"ООО «Экоград» · закупочные цены по направлениям",font=fr(26),fill=GRAY)
d.rectangle([M,250,W-M,262],fill=GREEN); d.rectangle([M,270,W-M,276],fill=DGREEN)

# KPI карточки
cards=[("19","направлений"),("266","расчётов цен"),("14","видов сырья"),("OK","формулы верны")]
cw=(W-2*M-3*20)//4; cy=300
for i,(big,lab) in enumerate(cards):
    x=M+i*(cw+20)
    d.rounded_rectangle([x,cy,x+cw,cy+130],radius=16,fill=(255,255,255),outline=(210,228,216),width=2)
    if big=="OK":
        check(x+cw/2-22,cy+28,40)
    else:
        ctext(x,x+cw,cy+24,big,fb(54),DGREEN)
    ctext(x,x+cw,cy+96,lab,fr(22),GRAY)

# находка НДС (плашка)
fy=cy+160
d.rounded_rectangle([M,fy,W-M,fy+118],radius=16,fill=LAMBER,outline=AMBER,width=2)
# восклицательный знак
d.polygon([(M+45,fy+78),(M+75,fy+22),(M+105,fy+78)],outline=AMBER,width=5)
d.line([M+75,fy+38,M+75,fy+62],fill=AMBER,width=5); d.ellipse([M+71,fy+66,M+79,fy+74],fill=AMBER)
d.text((M+135,fy+22),"Проверить: НДС считается ×1,22 (+22%)",font=fb(30),fill=(120,80,10))
d.text((M+135,fy+66),"Норма НДС — 20% (×1,20). Расхождение ~2 п.п. на всех плёнках/пластике.",font=fr(23),fill=(120,90,30))

# ---- горизонтальный бар-чарт ----
def barchart(y0,title,items,unit,color,fmt="{:.1f}"):
    d.text((M,y0),title,font=fb(30),fill=DGREEN)
    y=y0+50; bx=M+260; bw=W-M-bx-110; rowh=42
    mx=max(v for _,v in items) or 1
    for name,val in items:
        d.text((M,y+6),name.capitalize(),font=fr(24),fill=(40,40,40))
        L=int(bw*val/mx)
        d.rounded_rectangle([bx,y,bx+max(L,3),y+28],radius=6,fill=color)
        d.text((bx+max(L,3)+12,y+4),fmt.format(val),font=fb(22),fill=DGREEN)
        y+=rowh
    d.text((bx,y+4),unit,font=fr(20),fill=GRAY)
    return y+40

y=barchart(fy+150,"Закупочная цена без НДС по позициям (средняя)",price_sorted,"руб/кг",GREEN,"{:.1f}")
y=barchart(y+20,"Логистика на кг по позициям (средняя)",logi_sorted,"руб/кг",(70,150,210),"{:.2f}")

# аномалия
ay=y+10
d.rounded_rectangle([M,ay,W-M,ay+96],radius=14,fill=(255,235,235),outline=(210,90,90),width=2)
d.text((M+30,ay+18),"Аномалия:",font=fb(26),fill=(180,50,50))
d.text((M+30,ay+56),"«Ящик рр» (Андрей Белгород) — закупка 2,98 руб/кг: после логистики и маржи почти невыгодно.",font=fr(23),fill=(120,40,40))

# футер с формулой
fyf=ay+96+26
d.rounded_rectangle([M,fyf,W-M,fyf+74],radius=14,fill=DGREEN)
d.text((M+40,fyf+22),"Формула:  Закупка без НДС = Цена от офиса − Маржа − Дельта − (Логистика ÷ Вес)",font=fb(23),fill=(255,255,255))

img.save(OUT_PNG); img.convert("RGB").save(OUT_PDF,"PDF",resolution=150)
print("Сохранено:",OUT_PNG,"и",OUT_PDF)
