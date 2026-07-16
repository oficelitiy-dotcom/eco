# -*- coding: utf-8 -*-
"""Почётная грамота ЭКОГРАД — формат «минимал-модерн», 21×30 см (300 dpi).
Левое выравнивание, много воздуха, тонкие акцентные линии, основной логотип."""
import os, math
from PIL import Image, ImageDraw, ImageFont

ROOT=os.path.expanduser("/Users/mac/Desktop/eco")
OUT=os.path.join(ROOT,"Грамоты","Варианты"); os.makedirs(OUT,exist_ok=True)
LOGO=os.path.join(ROOT,"price-analytics/logo/ecograd-full.png")   # основной логотип

DPI=300; PXMM=DPI/25.4
PAGE_W_MM,PAGE_H_MM=210,300
W,H=round(PAGE_W_MM*PXMM),round(PAGE_H_MM*PXMM)

BG=(252,252,250); INK=(48,52,48); GREY=(128,132,128); GREY_LT=(214,218,213)
GREEN=(17,128,92); GREEN_DARK=(13,92,66); GOLD=(176,140,64)

S="/System/Library/Fonts/Supplemental/"
def TT(n,s): return ImageFont.truetype(S+n,s)
GEO=lambda s:TT("Georgia.ttf",s); GEO_B=lambda s:TT("Georgia Bold.ttf",s)
GEO_I=lambda s:TT("Georgia Italic.ttf",s)
AR=lambda s:TT("Arial.ttf",s); AR_B=lambda s:TT("Arial Bold.ttf",s); AR_BL=lambda s:TT("Arial Black.ttf",s)

def twd(d,s,f,tr=0):
    return d.textlength(s,font=f) if tr==0 else sum(d.textlength(c,font=f)+tr for c in s)-tr
def left(d,x,y,s,f,fill,tr=0):
    if tr==0: d.text((x,y),s,font=f,fill=fill); return
    for c in s: d.text((x,y),c,font=f,fill=fill); x+=d.textlength(c,font=f)+tr
def right(d,xr,y,s,f,fill):
    d.text((xr-d.textlength(s,font=f),y),s,font=f,fill=fill)
def wrap(d,s,f,mw):
    o,cur=[],""
    for w in s.split():
        t=(cur+" "+w).strip()
        if d.textlength(t,font=f)<=mw: cur=t
        else:
            if cur:o.append(cur)
            cur=w
    if cur:o.append(cur)
    return o
def para_left(d,x,y,s,f,fill,mw,lead):
    for ln in wrap(d,s,f,mw): d.text((x,y),ln,font=f,fill=fill); y+=lead
    return y
def crop_alpha(im):
    bb=im.getbbox(); return im.crop(bb) if bb else im
def fit(path,w):
    im=crop_alpha(Image.open(path).convert("RGBA"))
    return im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)

BODY1=("за стабильно высокие результаты, упорство в работе и разумную "
       "инициативу, приносящую общему делу реальную пользу.")
BODY2=("Ваш вклад — это не разовый успех, а постоянство, на которое можно "
       "рассчитывать. Благодарим за профессионализм и желаем дальнейших достижений.")
D_POST="Директор ООО «Экоград»"; D_NAME="А. С. Щемелинин"
CITY="г. Брянск"; DATE="«___»  _________  2026 г."
RECIPIENTS=[("Сковороднев Евгений",""),("Гурова Кристина","")]

def build(name,pos):
    img=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(img)
    x0=250; xr=W-250

    # логотип слева сверху (основной, цветной)
    logo=fit(LOGO,300); img.paste(logo,(x0,240),logo); d=ImageDraw.Draw(img)
    # год — справа сверху, деликатно
    right(d,xr,300,"2026",GEO_I(52),GREY)
    # тонкая линия под шапкой
    hy=640; d.line([(x0,hy),(xr,hy)],fill=GREY_LT,width=3)

    # заголовок — крупно, в две строки, слева, с акцентным штрихом
    ty=1120
    d.rectangle([x0, ty+14, x0+16, ty+300], fill=GREEN)   # вертикальный акцент
    tx=x0+70
    left(d,tx,ty,"ПОЧЁТНАЯ",AR_BL(150),GREEN_DARK,tr=1)
    left(d,tx,ty+168,"ГРАМОТА",AR_BL(150),GREEN_DARK,tr=1)

    y=ty+430
    left(d,x0,y,"Н А Г Р А Ж Д А Е Т С Я",AR(44),GREY,tr=3); y+=118
    left(d,x0,y,name,GEO_B(120),GREEN_DARK); y+=int(120*1.28)
    d.rectangle([x0,y,x0+300,y+9],fill=GOLD); y+=70

    mw=min(1560,xr-x0)
    y=para_left(d,x0,y,BODY1,GEO(58),INK,mw,94); y+=44
    y=para_left(d,x0,y,BODY2,GEO(54),INK,mw,88)

    # нижняя тонкая линия + подписи
    by=H-470
    d.line([(x0,by-170),(xr,by-170)],fill=GREY_LT,width=3)
    # директор — слева
    left(d,x0,by-96,D_POST,AR(42),GREY)
    d.line([(x0,by),(x0+520,by)],fill=INK,width=2)
    left(d,x0,by+18,D_NAME,GEO_I(52),INK)
    # город/дата — справа
    x2=xr-520
    right(d,xr,by-96,CITY,AR(42),GREY)
    d.line([(x2,by),(xr,by)],fill=INK,width=2)
    right(d,xr,by+18,DATE,GEO_I(46),INK)

    # маленькая печать-монограмма справа у имени (единственный доп. акцент)
    sc_x=xr-150; sc_y=ty+300; R=132
    d.ellipse([sc_x-R,sc_y-R,sc_x+R,sc_y+R],outline=GREEN,width=6)
    d.ellipse([sc_x-R+16,sc_y-R+16,sc_x+R-16,sc_y+R-16],outline=GOLD,width=2)
    mf=GEO_B(120); t="ЭГ"
    d.text((sc_x-d.textlength(t,font=mf)/2,sc_y-sum(mf.getmetrics())/2-4),t,font=mf,fill=GREEN_DARK)
    return img

def save_docx(png,docx):
    from docx import Document
    from docx.shared import Mm,Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
    doc=Document(); sec=doc.sections[0]
    sec.page_width=Mm(PAGE_W_MM); sec.page_height=Mm(PAGE_H_MM)
    sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=Mm(0)
    sec.header_distance=sec.footer_distance=Mm(0)
    p=doc.paragraphs[0] if doc.paragraphs else doc.add_paragraph()
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(0); p.paragraph_format.space_after=Pt(0)
    p.paragraph_format.line_spacing_rule=WD_LINE_SPACING.SINGLE
    r=p.add_run(); r.font.size=Pt(1); r.add_picture(png,width=Mm(PAGE_W_MM-2))
    doc.save(docx)

def slug(s): return s.replace(" ","_")
for name,pos in RECIPIENTS:
    img=build(name,pos)
    base=os.path.join(OUT,f"Грамота_{slug(name)}__вариант7_минимал")
    img.save(base+".png","PNG",dpi=(DPI,DPI))
    img.save(base+".pdf","PDF",resolution=DPI)
    try: save_docx(base+".png",base+".docx")
    except Exception as e:
        import traceback; traceback.print_exc(); print("docx skip:",e)
    print("saved:",base)
print("Готово.",OUT)
