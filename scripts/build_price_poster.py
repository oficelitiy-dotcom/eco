# -*- coding: utf-8 -*-
"""Прайс Экоград для поставщика: 4 блока сырья с условиями, цены без/с НДС,
персональное обращение. Генерит общий образец + индивидуальный на каждого поставщика."""
import re, os, openpyxl
from PIL import Image, ImageDraw, ImageFont

DL="/Users/mac/Downloads"
FOLDER=f"{DL}/Прайсы поставщикам — 4 цены"; os.makedirs(FOLDER, exist_ok=True)
LOGO="/Users/mac/Desktop/Логотип Экограда/ecologo.png"
FB="/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FR="/System/Library/Fonts/Supplemental/Arial.ttf"
def fb(s): return ImageFont.truetype(FB,s)
def fr(s): return ImageFont.truetype(FR,s)

W,H=1240,2100
GREEN=(33,140,82); DGREEN=(20,96,55); LIGHT=(233,246,238); BG=(245,250,246); GRAY=(90,90,90)

STRUCT=[
 ("Макулатура","масса груза от 18 т · влажность не более 10%",["Картон","Архив","Книга"]),
 ("Плёнка","масса от 18 т · засор не более 5%",["ПВД","ПВД цвет","Стрейч","Стрейч цвет"]),
 ("Пластик","масса от 10 т · засор не более 3%",["ПНД канистра","ПНД канистра хим","ПЭТ бутылка","ПП ящик"]),
 ("Биг-бег","масса 17 т · засор не более 3%",["Биг-бег 2х стропный","Биг-бег 4х стропный"]),
]
# цены закупки (медиана по направлениям, цены 29.06): (без НДС, с НДС, Факт оплата, Пост оплата)
PRICES={
 "Картон":(9.4,None,9.4,9.1), "Архив":(14.4,None,14.4,14.4), "Книга":(11.1,None,11.1,11.1),
 "ПВД":(29.2,35.6,35.6,34.6), "ПВД цвет":(17.6,21.4,21.4,21.3),
 "Стрейч":(22.9,27.9,27.9,27.8), "Стрейч цвет":(17.6,21.4,21.4,21.3),
 "ПНД канистра":(24.1,29.4,29.4,29.1), "ПНД канистра хим":(21.7,26.5,26.5,26.2),
 "ПЭТ бутылка":(16.9,20.6,20.6,20.6), "ПП ящик":(4.4,5.4,5.4,5.3),
 "Биг-бег 2х стропный":(27.7,33.8,33.8,32.8), "Биг-бег 4х стропный":(19.6,24.0,24.0,23.2),
}

def generate(company=None, contact=None, prices=None, date=None, price_cols=None):
    PR = prices if prices is not None else PRICES
    img=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(img)
    def ctext(x0,x1,yy,txt,font,fill):
        w=d.textlength(txt,font=font); d.text((x0+(x1-x0-w)/2,yy),txt,font=font,fill=fill)
    def rtext(xr,yy,txt,font,fill):
        w=d.textlength(txt,font=font); d.text((xr-w,yy),txt,font=font,fill=fill)
    def draw_check(x,y,s,col=GREEN):
        d.line([x,y+s*0.55,x+s*0.4,y+s],fill=col,width=6); d.line([x+s*0.4,y+s,x+s,y],fill=col,width=6)
    d.polygon([(0,0),(360,0),(0,360)],fill=LIGHT); d.polygon([(W,H),(W-360,H),(W,H-360)],fill=LIGHT)
    M=80
    # лого + название
    logo=Image.open(LOGO).convert("RGBA")
    lh=190; lw=int(logo.size[0]*lh/logo.size[1]); logo=logo.resize((lw,lh),Image.LANCZOS)
    img.paste(logo,(M,70),logo)
    tx=M+lw+40
    d.text((tx,95),"ООО «ЭКОГРАД»",font=fb(48),fill=DGREEN)
    d.text((tx,158),"приём вторсырья" + (f" · прайс от {date}" if date else ""),font=fr(28),fill=GRAY)
    d.text((tx,200),"г. Брянск · работаем с юр. и физ. лицами",font=fr(26),fill=GRAY)
    d.rectangle([M,300,W-M,312],fill=GREEN); d.rectangle([M,320,W-M,326],fill=DGREEN)
    # титул
    d.rounded_rectangle([M,360,W-M,490],radius=20,fill=GREEN)
    ctext(M,W-M,382,"ЗАКУПАЕМ ВТОРСЫРЬЁ",fb(58),(255,255,255))
    ctext(M,W-M,452,"МАКУЛАТУРА  ·  ПЛЁНКА  ·  ПЛАСТИК",fb(30),(225,245,232))
    # персональное обращение (в светлой плашке, имя — крупно)
    l1 = f"Здравствуйте, {contact}!" if contact else "Здравствуйте!"
    l2 = "Готовы закупать ваше вторсырьё на выгодных условиях"
    d.rounded_rectangle([M,502,W-M,584],radius=14,fill=(213,235,221))
    ctext(M,W-M,510,l1,fb(36),DGREEN)
    ctext(M,W-M,552,l2,fr(24),(60,90,72))
    # таблица — настраиваемый набор ценовых колонок (idx в кортеже цен, подпись)
    DEFAULT_PRICE_COLS=[(0,"БЕЗ НДС"),(1,"С НДС"),(2,"ФАКТ"),(3,"ПОСТ")]
    pcols = price_cols if price_cols is not None else DEFAULT_PRICE_COLS
    ncol=len(pcols)
    lblsz, subsz, valsz = (20,15,26) if ncol<=4 else (15,11,21)   # ужимаем шрифт при многих колонках
    nameW = 360 if ncol<=4 else 300
    ty=606; rowh=50; CAT=42; PX0=M+nameW; end=W-M; cw=(end-PX0)/ncol
    # каждый элемент pcols: (idx, подпись) или (idx, подпись, вторая_строка)
    cols=[(PX0+i*cw, PX0+(i+1)*cw, e[0], e[1], (e[2] if len(e)>2 else "руб/кг")) for i,e in enumerate(pcols)]
    d.rectangle([M,ty,W-M,ty+62],fill=DGREEN)
    d.text((M+24,ty+18),"НАИМЕНОВАНИЕ",font=fb(24 if ncol<=4 else 20),fill=(255,255,255))
    for a,b,idx,lbl,sub in cols:
        ctext(a,b,ty+9,lbl,fb(lblsz),(255,255,255)); ctext(a,b,ty+37,sub,fr(subsz),(210,235,220))
    y=ty+62
    for cat,cond,its in STRUCT:
        d.rectangle([M,y,W-M,y+CAT],fill=(205,231,215))
        d.text((M+24,y+8),cat.upper(),font=fb(22),fill=DGREEN)
        rtext(W-M-20,y+12,cond,fr(18),(60,105,78))
        y+=CAT
        for i,it in enumerate(its):
            d.rectangle([M,y,W-M,y+rowh],fill=(255,255,255) if i%2==0 else LIGHT)
            d.text((M+24,y+14),it,font=fr(valsz),fill=(30,30,30))
            vals=PR.get(it,(None,None,None,None))
            for a,b,idx,lbl,sub in cols:
                v=vals[idx] if idx < len(vals) else None
                s=(f"{v:.2f}".replace('.',',')) if v is not None else "—"
                ctext(a,b,y+14,s,fr(valsz),(20,20,20))
            y+=rowh
    for a,b,idx,lbl,sub in cols: d.line([a,ty,a,y],fill=(200,218,206),width=2)
    d.rectangle([M,ty,W-M,y],outline=(200,218,206),width=2)
    # пояснение колонок (без названий заводов)
    if ncol>=4:
        notes=[
          "ФАКТ ОПЛАТА — оплата сразу после получения акта от завода: цена со скидкой за ранний платёж (зависит от срока завода).",
          "ПОСТ ОПЛАТА — оплата по сроку отсрочки, базовая цена.   с НДС — цена с НДС 22%,   без НДС — без него.",
        ]
        for k,t in enumerate(notes):
            ctext(M,W-M,y+12+k*28,t,fr(19),(70,90,78))
        y+=12+2*28
    # примечание: цены с учётом логистики
    ctext(M,W-M,y+14,"Цены в руб/кг, с учётом логистики — вывоз нашим транспортом",fb(23),DGREEN)
    # преимущества
    by=y+58
    for i,txt in enumerate(["Вывоз нашим транспортом","Оплата нал / безнал","Честный вес и приёмка"]):
        bx=M+i*((W-2*M)//3); draw_check(bx,by+4,22); d.text((bx+38,by),txt,font=fr(24),fill=(60,60,60))
    # контакты
    fy=by+62
    d.rounded_rectangle([M,fy,W-M,fy+252],radius=20,fill=DGREEN)
    d.text((M+50,fy+26),"Менеджер  ·  Кристина",font=fb(34),fill=(255,255,255))
    d.text((M+50,fy+82),"Тел.:  8 962 139 74 26",font=fb(36),fill=(255,255,255))
    d.text((M+50,fy+136),"E-mail:  transit32@grad.eco",font=fr(30),fill=(220,240,228))
    d.text((M+50,fy+174),"Сайт:  grad.eco",font=fr(30),fill=(220,240,228))
    d.text((M+50,fy+212),"Адрес:  г. Брянск, проспект Московский, д. 106, офис 513",font=fr(27),fill=(220,240,228))
    return img

def save(img, path_noext):
    img.save(path_noext+".png"); img.convert("RGB").save(path_noext+".pdf","PDF",resolution=150)

if __name__ == "__main__":
    # ---- образец (общий) ----
    save(generate(), f"{DL}/Прайс_Экоград_поставщику")
    print("образец готов")
    # ---- индивидуально по каждому поставщику ----
    wb=openpyxl.load_workbook(f"{DL}/Покупатели-поставщики.xlsx", data_only=True)
    ws=wb["Поставщики"]; rows=list(ws.iter_rows(values_only=True))
    n=0
    for r in rows[2:]:
        if not r or not r[0] or not str(r[0]).strip(): continue
        company=str(r[0]).strip(); contact=str(r[1]).strip() if r[1] else None
        fname=re.sub(r'[\\/:*?"<>|]',' ',company)[:60]
        save(generate(company, contact), f"{FOLDER}/{fname}")
        n+=1
    print(f"индивидуальных прайсов: {n} → {FOLDER}")
