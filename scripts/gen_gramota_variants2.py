# -*- coding: utf-8 -*-
"""Почётная грамота ЭКОГРАД — новые НЕпохожие макеты, 21×30 см (300 dpi).
Вариант 5 «Тёмный изумруд + золото» (тёмный фон, премиум).
Вариант 6 «Боковая панель» (вертикальный двухколоночный, редакторский)."""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = "/Users/mac/Desktop/eco"
OUT  = os.path.join(ROOT, "Грамоты", "Варианты"); os.makedirs(OUT, exist_ok=True)
LOGO_SQ  = os.path.join(ROOT, "price-analytics/logo/ecograd-full.png")
LOGO_WHT = os.path.join(ROOT, "price-analytics/logo/ecograd-dark.png")   # белый вордмарк

DPI = 300; PXMM = DPI/25.4
PAGE_W_MM, PAGE_H_MM = 210, 300
W, H = round(PAGE_W_MM*PXMM), round(PAGE_H_MM*PXMM)
CXP = W//2

# палитра
CREAM   = (238, 241, 233)
WHITE   = (255, 255, 255)
INK     = (54, 58, 54)
GREY    = (120, 124, 120)
GREEN       = (17, 128, 92)
GREEN_DARK  = (13, 92, 66)
GREEN_DEEP  = (9, 62, 45)
GREEN_BG_T  = (13, 80, 58)
GREEN_BG_B  = (8, 52, 38)
GREEN_SOFT  = (150, 196, 176)
GOLD    = (198, 162, 90)
GOLD_LT = (230, 203, 138)
GOLD_DK = (150, 118, 56)

S = "/System/Library/Fonts/Supplemental/"
def TT(n, s): return ImageFont.truetype(S+n, s)
GEO=lambda s:TT("Georgia.ttf",s); GEO_B=lambda s:TT("Georgia Bold.ttf",s)
GEO_I=lambda s:TT("Georgia Italic.ttf",s); GEO_BI=lambda s:TT("Georgia Bold Italic.ttf",s)

def twd(d,s,f,tr=0):
    return d.textlength(s,font=f) if tr==0 else sum(d.textlength(c,font=f)+tr for c in s)-tr
def center(d,cx,y,s,f,fill,tr=0):
    x=cx-twd(d,s,f,tr)/2
    if tr==0: d.text((x,y),s,font=f,fill=fill)
    else:
        for c in s: d.text((x,y),c,font=f,fill=fill); x+=d.textlength(c,font=f)+tr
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
def para(d,cx,y,s,f,fill,mw,lead):
    for ln in wrap(d,s,f,mw):
        d.text((cx-d.textlength(ln,font=f)/2,y),ln,font=f,fill=fill); y+=lead
    return y
def crop_alpha(im):
    bb=im.getbbox(); return im.crop(bb) if bb else im
def fit(path,w):
    im=crop_alpha(Image.open(path).convert("RGBA"))
    return im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)
def knockout(path,color,w):
    """Одноцветный «выворот» логотипа для тёмного/цветного фона:
    тёмные (зелёные) части → color, внутренние светлые → прозрачные (виден фон)."""
    im=fit(path,w); arr=np.array(im); rgb=arr[...,:3].astype(int); a=arr[...,3]
    lum=rgb.mean(axis=2)
    dark=(a>30)&(lum<150); light=(a>30)&(lum>=150)
    arr[dark,0],arr[dark,1],arr[dark,2]=color
    arr[light,3]=0
    return Image.fromarray(arr)
def star(d,cx,cy,r,col,rot=-90):
    pts=[]
    for i in range(10):
        rr=r if i%2==0 else r*0.42; a=math.radians(rot+i*36)
        pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
    d.polygon(pts,fill=col)

# контент
BODY1=("за стабильно высокие результаты, упорство в работе и разумную "
       "инициативу, приносящую общему делу реальную пользу.")
BODY2=("Ваш вклад — это не разовый успех, а постоянство, на которое можно "
       "рассчитывать. Благодарим за профессионализм и желаем дальнейших достижений.")
D_POST="Директор ООО «Экоград»"; D_NAME="А. С. Щемелинин"
CITY="г. Брянск"; DATE="«___»  _________  2026 г."
RECIPIENTS=[("Сковороднев Евгений",""),("Гурова Кристина","")]

# ==================================================================
# ВАРИАНТ 5 — «Тёмный изумруд + золото»
# ==================================================================
def gold_corner(d,x,y,sx,sy):
    for i,rr in enumerate((150,104,60)):
        col=GOLD if i%2==0 else GOLD_LT
        bb=[x-rr,y-rr,x+rr,y+rr]
        if sx>0 and sy>0: s,e=180,270
        elif sx<0 and sy>0: s,e=270,360
        elif sx<0 and sy<0: s,e=0,90
        else: s,e=90,180
        d.arc(bb,s,e,fill=col,width=6 if i!=1 else 3)
    for k,rr in enumerate((188,224,260)):
        px=x+sx*rr*0.66; py=y+sy*rr*0.66; rad=10-k*2
        d.ellipse([px-rad,py-rad,px+rad,py+rad],fill=GOLD_LT if k==1 else GOLD)

def theme_dark(name,pos):
    # вертикальный градиент фон
    t=np.array(GREEN_BG_T,float); b=np.array(GREEN_BG_B,float)
    g=np.linspace(0,1,H)[:,None]
    col=(t[None,:]*(1-g)+b[None,:]*g)
    arr=np.repeat(col[:,None,:],W,axis=1).astype(np.uint8)
    img=Image.fromarray(arr).convert("RGBA"); d=ImageDraw.Draw(img,"RGBA")
    # золотые рамки
    d.rounded_rectangle([108,108,W-108,H-108],radius=22,outline=GOLD,width=6)
    d.rounded_rectangle([130,130,W-130,H-130],radius=14,outline=GOLD_DK,width=2)
    ci=190
    gold_corner(d,ci,ci,+1,+1); gold_corner(d,W-ci,ci,-1,+1)
    gold_corner(d,ci,H-ci,+1,-1); gold_corner(d,W-ci,H-ci,-1,-1)
    # логотип (белый вордмарк)
    logo=fit(LOGO_WHT,780); img.alpha_composite(logo,(CXP-logo.width//2,236)); d=ImageDraw.Draw(img,"RGBA")
    y=236+logo.height+40
    center(d,CXP,y,"ПОЧЁТНАЯ  ГРАМОТА",GEO_B(120),GOLD_LT,tr=12); y+=214
    # золотой разделитель
    d.line([(CXP-360,y),(CXP-40,y)],fill=GOLD,width=3); d.line([(CXP+40,y),(CXP+360,y)],fill=GOLD,width=3)
    d.polygon([(CXP,y-13),(CXP+13,y),(CXP,y+13),(CXP-13,y)],fill=GOLD_LT); y+=94
    center(d,CXP,y,"награждается",GEO_I(60),CREAM); y+=126
    center(d,CXP,y,name,GEO_B(124),WHITE,tr=2); y+=182
    if pos: center(d,CXP,y,pos,GEO_I(56),CREAM); y+=92
    y+=20; mw=W-2*430
    y=para(d,CXP,y,BODY1,GEO(60),CREAM,mw,92); y+=44
    y=para(d,CXP,y,BODY2,GEO(56),CREAM,mw,86)
    # золотая медаль
    mc_y=H-1140; R=150
    d.ellipse([CXP-R,mc_y-R,CXP+R,mc_y+R],outline=GOLD,width=8)
    d.ellipse([CXP-R+18,mc_y-R+18,CXP+R-18,mc_y+R-18],outline=GOLD_DK,width=3)
    d.ellipse([CXP-R+30,mc_y-R+30,CXP+R-30,mc_y+R-30],fill=(11,70,52))
    bf=GEO_B(150); tt="ЭГ"
    d.text((CXP-d.textlength(tt,font=bf)/2,mc_y-sum(bf.getmetrics())/2-6),tt,font=bf,fill=GOLD_LT)
    star(d,CXP,mc_y-R-6,30,GOLD_LT)
    center(d,CXP,mc_y+R+30,"2026",GEO_I(40),GOLD)
    # подписи (кремовые, золотые линии)
    by=H-560; lx,rx,half=168+250,W-168-250,235
    center(d,lx,by-96,D_POST,GEO(44),GREEN_SOFT)
    d.line([(lx-half,by),(lx+half,by)],fill=GOLD,width=2)
    center(d,lx,by+18,D_NAME,GEO_I(52),CREAM)
    center(d,rx,by-96,CITY,GEO(44),GREEN_SOFT)
    d.line([(rx-half,by),(rx+half,by)],fill=GOLD,width=2)
    center(d,rx,by+18,DATE,GEO_I(44),CREAM)
    return img.convert("RGB")

# ==================================================================
# ВАРИАНТ 6 — «Боковая панель» (двухколоночный)
# ==================================================================
def vtext(s,f,fill,tr=0):
    tmp=Image.new("RGBA",(2600,240),(0,0,0,0)); dd=ImageDraw.Draw(tmp)
    x=20
    for c in s:
        dd.text((x,20),c,font=f,fill=fill); x+=dd.textlength(c,font=f)+tr
    tmp=crop_alpha(tmp)
    return tmp.rotate(90,expand=True)

def theme_side(name,pos):
    img=Image.new("RGBA",(W,H),(250,250,248)); d=ImageDraw.Draw(img,"RGBA")
    PW=902                                  # ширина панели
    d.rectangle([0,0,PW,H],fill=GREEN_DARK)
    d.rectangle([PW,0,PW+16,H],fill=GOLD)
    # тонкая рамка справа
    d.rectangle([PW+70,70,W-70,H-70],outline=GREEN_SOFT,width=2)
    # --- панель ---
    pcx=PW//2
    logo=fit(LOGO_WHT,640); img.alpha_composite(logo,(pcx-logo.width//2,210)); d=ImageDraw.Draw(img,"RGBA")
    # вертикальный заголовок
    vt=vtext("ПОЧЁТНАЯ ГРАМОТА",GEO_B(120),GOLD_LT,tr=14)
    img.alpha_composite(vt,(pcx-vt.width//2-10,(H-vt.height)//2+40)); d=ImageDraw.Draw(img,"RGBA")
    # звезда + год внизу панели
    star(d,pcx,H-360,58,GOLD_LT); star(d,pcx,H-360,26,GREEN_DARK)
    center(d,pcx,H-250,"2026",GEO_I(46),GOLD_LT)
    # --- правая колонка (блок центрируем по вертикали) ---
    rx0=PW+16; rw=W-rx0; rcx=rx0+rw//2; mw=rw-2*150
    fs=118; nf=GEO_B(fs)
    while twd(d,name,nf)>rw-220 and fs>70: fs-=4; nf=GEO_B(fs)
    b1=wrap(d,BODY1,GEO(56),mw); b2=wrap(d,BODY2,GEO(52),mw)
    block_h=132+int(fs*1.35)+64+len(b1)*88+42+len(b2)*80
    rtop,rbot=300,H-760
    y=rtop+((rbot-rtop)-block_h)//2
    center(d,rcx,y,"награждается",GEO_I(60),GOLD_DK); y+=132
    center(d,rcx,y,name,nf,GREEN_DARK,tr=1); y+=int(fs*1.35)
    d.rectangle([rcx-210,y,rcx+210,y+6],fill=GOLD); y+=64
    for ln in b1: d.text((rcx-d.textlength(ln,font=GEO(56))/2,y),ln,font=GEO(56),fill=INK); y+=88
    y+=42
    for ln in b2: d.text((rcx-d.textlength(ln,font=GEO(52))/2,y),ln,font=GEO(52),fill=INK); y+=80
    # подписи в правой колонке
    by=H-560; lx=rx0+rw*0.30; rgx=rx0+rw*0.70; half=190
    center(d,lx,by-92,D_POST,GEO(40),GREY)
    d.line([(lx-half,by),(lx+half,by)],fill=INK,width=2)
    center(d,lx,by+16,D_NAME,GEO_I(48),INK)
    center(d,rgx,by-92,CITY,GEO(40),GREY)
    d.line([(rgx-half,by),(rgx+half,by)],fill=INK,width=2)
    center(d,rgx,by+16,DATE,GEO_I(40),INK)
    return img.convert("RGB")

# ---- вывод ----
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
    r=p.add_run(); r.font.size=Pt(1)
    r.add_picture(png,width=Mm(PAGE_W_MM-2))
    doc.save(docx)

VARIANTS=[("вариант5_тёмный-изумруд",theme_dark),
          ("вариант6_боковая-панель",theme_side)]
def slug(s): return s.replace(" ","_")
for vname,fn in VARIANTS:
    for name,pos in RECIPIENTS:
        img=fn(name,pos)
        base=os.path.join(OUT,f"Грамота_{slug(name)}__{vname}")
        img.save(base+".png","PNG",dpi=(DPI,DPI))
        img.save(base+".pdf","PDF",resolution=DPI)
        try: save_docx(base+".png",base+".docx")
        except Exception as e:
            import traceback; traceback.print_exc(); print("docx skip:",e)
        print("saved:",base)
print("Готово.",OUT)
