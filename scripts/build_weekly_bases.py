# -*- coding: utf-8 -*-
"""Еженедельный отчёт по базам: отгрузки по базам, закуп (поставщики+позиции),
выработка сотрудников (прессовка/сортировка) + рейтинг.
Настройка на новую неделю — только блок «ПЕРИОД» ниже."""
import openpyxl, glob, re
from collections import defaultdict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, Reference

DL="/Users/mac/Downloads"
# ================= ПЕРИОД (единственное, что меняется от недели к неделе) =================
MONTH="07"
DAYS=("09","10","11","13","14","15")          # рабочие дни (вс — выходной, отчёта нет)
LABEL="09–15.07"                              # для заголовков внутри книги
OUT=f"{DL}/Еженедельный отчёт по базам {DAYS[0]}-{DAYS[-1]}.{MONTH}.xlsx"

# день из имени файла: терпит «09.07», «13. 07», «18 07» — имена приходят руками, разнобой
DATE_RE=re.compile(r'(\d{2})[.\s]\s*'+MONTH+r'\b')
def fday(f):
    m=DATE_RE.search(f.rsplit("/",1)[-1])
    return m.group(1) if m else None
FILES=[f for f in sorted(glob.glob(f"{DL}/*по базам*.xlsx"))
       if "Еженедельн" not in f and fday(f) in DAYS]
_missing=set(DAYS)-{fday(f) for f in FILES}
if _missing: raise SystemExit(f"НЕТ ФАЙЛОВ ЗА ДНИ: {sorted(_missing)} — отчёт был бы неполным, останавливаюсь")

def num(x):
    if x is None: return 0.0
    if isinstance(x,(int,float)): return float(x)
    s=str(x).replace("\xa0","").replace(" ","").replace("₽","")
    if "," in s and "." in s: s=s.replace(",","")
    elif "," in s: s=s.replace(",",".")
    try: return float(s)
    except: return 0.0
def npos(s):
    s=str(s).strip().lower()
    return s
def disp(s):
    s=str(s).strip(); return s[:1].upper()+s[1:] if s else s
def clean_emp(name):
    name=re.sub(r'\(.*?\)','',str(name))
    toks=name.split()
    while toks and toks[-1].lower().strip('.') in {'сорт','стаж','прес','прессовка','сортировка','сортир'}: toks.pop()
    return ' '.join(toks).strip()
def is_date(v):
    return hasattr(v,'year') or bool(re.match(r'^\d{4}-\d{2}-\d{2}',str(v))) or str(v).strip()=="Дата"

# --- дата самой строки (колонка «Дата» слева от блока) ---------------------------------
# Дневные файлы НЕ обнуляются: строки прошлых дней кочуют из файла в файл. Дату брать
# только отсюда — по имени файла один и тот же факт посчитается столько раз, в скольких
# файлах он застрял (10.07 у Орла лежало в трёх → прессовка была завышена вдвое).
PERIOD={f"{d}.{MONTH}" for d in DAYS}
def rdate(v):
    if hasattr(v,'year'): return f"{v.day:02d}.{v.month:02d}"
    m=re.match(r'^(\d{4})-(\d{2})-(\d{2})',str(v or ""))
    if m: return f"{m.group(3)}.{m.group(2)}"
    m=re.match(r'^(\d{2})[.\s]\s*(\d{2})',str(v or "").strip())
    if m: return f"{m.group(1)}.{m.group(2)}"
    return ""
SEEN=set(); DROP={"чужой день":0,"дубль":0}
def take(kind,date,key,strict=True):
    """Факт учитывать? Отсекает чужие дни и повторы одного факта из разных файлов.
    strict=False — у блока нет колонки «Дата» (отгрузки): период не проверяем."""
    if strict:
        if not date: return False
        if date not in PERIOD: DROP["чужой день"]+=1; return False
    k=(kind,date)+key
    if k in SEEN: DROP["дубль"]+=1; return False
    SEEN.add(k); return True

def find(rows,text):
    out=[]
    for ri,row in enumerate(rows):
        for ci,v in enumerate(row):
            if v is not None and str(v).strip()==text: out.append((ri,ci))
    return out
STOP={"итого","общий итог","итог"}
def read_rows(rows,hr,colmap,mass_key):
    res=[]; r=hr+1
    while r<len(rows):
        row=rows[r]
        g=lambda c:(row[c] if 0<=c<len(row) else None)
        anyv=any(g(c) not in (None,"") for c in colmap.values())
        if not anyv: break
        rec={k:g(c) for k,c in colmap.items()}; rec["_r"]=r      # _r — чтобы дочитать «Дату» вне colmap
        lab=str(rec.get("вид","")).strip().lower()
        if lab not in STOP and num(rec[mass_key])!=0 or (lab not in STOP and rec[mass_key] not in (None,"")):
            res.append(rec)
        r+=1
    return res

# заголовок слева от «Вид продукции», помечающий блок отгрузок (в исходниках разнобой)
OTGR_HDR={"номер машины","машина","№ машины","номер авто"}
def cell(rows,r,c):
    return rows[r][c] if 0<=r<len(rows) and 0<=c<len(rows[r]) else None

def hidden_cols(ws):
    """Столбцы, скрытые автором исходника (1-based). Файл делают из вчерашнего: старые
    столбцы ПРЯЧУТ, новые дописывают. В Excel протухшего не видно, а openpyxl читает его
    как обычные данные — отсюда и брался двойной счёт. Скрыт = автор пометил «не считать»."""
    h=set()
    for k,d in ws.column_dimensions.items():
        if not d.hidden: continue
        if d.min and d.max: h.update(range(d.min,d.max+1))
        else: h.add(openpyxl.utils.column_index_from_string(k))
    return h

zakup=[]; otgruz=[]; press=[]; sort_=[]
SKIP_HID=0
for f in FILES:
    wb=openpyxl.load_workbook(f, data_only=True)
    for sh in wb.sheetnames:
        if sh.strip().lower()=="сверка": continue
        base=sh.strip(); rows=[list(r) for r in wb[sh].iter_rows(values_only=True)]
        HID=hidden_cols(wb[sh])
        for (hr,ci) in find(rows,"Вид продукции"):
            if ci+1 in HID: SKIP_HID+=1; continue                              # автор спрятал = протухло
            left=str(rows[hr][ci-1]).strip() if ci-1>=0 and rows[hr][ci-1] else ""
            if left=="Поставщик":
                if str(cell(rows,hr,ci-2) or "").strip()!="Дата": continue     # без даты факт не проверить
                for x in read_rows(rows,hr,{"пост":ci-1,"вид":ci,"масса":ci+1,"цена":ci+2,"сумма":ci+3},"масса"):
                    p=str(x["пост"]).strip(); v=str(x["вид"]).strip(); m=num(x["масса"]); s=num(x["сумма"])
                    d=rdate(cell(rows,x["_r"],ci-2))
                    if s>0 and take("z",d,(base,p,v,m,s)):
                        zakup.append((base,p,v,m,s,d))
            elif left.lower() in OTGR_HDR:
                # Дедупа тут НЕТ намеренно. Блоки отгрузок между файлами не кочуют (проверено по всей
                # истории: 0 межфайловых дублей), защищать нечего. А ключ без даты молча съел бы две
                # законные одинаковые отгрузки одного дня — одна машина возит один вид не по разу.
                for x in read_rows(rows,hr,{"маш":ci-1,"вид":ci,"масса":ci+1},"масса"):
                    v=str(x["вид"]).strip(); m=num(x["масса"])
                    if m>0: otgruz.append((base,v,m,fday(f)+"."+MONTH))
        for (hr,ci) in find(rows,"Пресс"):
            if ci+1 in HID: SKIP_HID+=1; continue
            if str(cell(rows,hr,ci-1) or "").strip()!="Дата": continue         # иначе это плашка, а не шапка
            for x in read_rows(rows,hr,{"emp":ci,"вид":ci+1,"масса":ci+2},"масса"):
                e=clean_emp(x["emp"]); v=str(x["вид"]).strip(); m=num(x["масса"])
                d=rdate(cell(rows,x["_r"],ci-1))
                if e and not is_date(x["emp"]) and m>0 and take("p",d,(base,e,v,m)):
                    press.append((base,e,v,m,d))
        for (hr,ci) in find(rows,"Сортировка"):
            if ci+1 in HID: SKIP_HID+=1; continue
            if str(cell(rows,hr,ci-1) or "").strip()!="Дата": continue
            for x in read_rows(rows,hr,{"emp":ci,"сырье":ci+1,"вид":ci+2,"масса":ci+3},"масса"):
                e=clean_emp(x["emp"]); rw=str(x["сырье"]).strip(); v=str(x["вид"]).strip(); m=num(x["масса"])
                d=rdate(cell(rows,x["_r"],ci-1))
                if e and not is_date(x["emp"]) and m>0 and take("s",d,(base,e,rw,v,m)):
                    sort_.append((base,e,rw,v,m,d))

# ----- цена-карта для оценки стоимости -----
pm_m=defaultdict(float); pm_s=defaultdict(float)
for b,p,v,m,s,d in zakup: pm_m[npos(v)]+=m; pm_s[npos(v)]+=s
def price(pos):
    p=npos(pos)
    k=re.sub(r"\(.*?\)","",p).replace("тюк ","").replace("с/х","").strip()
    for key in (p, p.replace("тюк ","").strip(), k):
        if pm_m.get(key,0)>0: return pm_s[key]/pm_m[key]
    w=k.split()[0] if k.split() else ""                       # фолбэк по первому слову (пвд/стрейч/картон…)
    best=None
    for key,mv in pm_m.items():
        if mv>0 and key.split() and key.split()[0]==w and (best is None or mv>pm_m[best]): best=key
    return pm_s[best]/pm_m[best] if best else 0.0

# ================= АГРЕГАЦИЯ ПО БАЗАМ =================
from collections import defaultdict as dd
# ручные отгрузки (нет в исходных файлах): база -> [(вид, масса, цена отгрузки ₽/кг, сумма отгрузки ₽), ...]
# ВНИМАНИЕ: данные привязаны к периоду — при смене недели очищать, иначе чужие отгрузки уедут в новый отчёт.
OTGR_MANUAL={}
otgr_base=dd(lambda:dd(float))               # база -> вид -> масса
otgr_sum =dd(lambda:dd(float))               # база -> вид -> реальная сумма отгрузки (если известна)
otgr_real=dd(lambda:dd(bool))                # флаг: сумма реальная, а не оценка
for b,v,m,d in otgruz: otgr_base[b][disp(v)]+=m
for b,lst in OTGR_MANUAL.items():
    for v,m,pr,s in lst:
        otgr_base[b][disp(v)]+=m; otgr_sum[b][disp(v)]+=s; otgr_real[b][disp(v)]=True
zsup_base=dd(lambda:dd(lambda:[0.0,0.0]))
zpos_base=dd(lambda:dd(lambda:[0.0,0.0]))
for b,p,v,m,s,d in zakup:
    zsup_base[b][p][0]+=m; zsup_base[b][p][1]+=s
    zpos_base[b][disp(v)][0]+=m; zpos_base[b][disp(v)][1]+=s
press_base=dd(lambda:dd(float)); pressv_base=dd(lambda:dd(float))
for b,e,pos,m,d in press: press_base[b][e]+=m; pressv_base[b][e]+=m*price(pos)
sort_base=dd(lambda:dd(float)); sortv_base=dd(lambda:dd(float))
for b,e,raw,pos,m,d in sort_: sort_base[b][e]+=m; sortv_base[b][e]+=m*price(pos)
press_bev=dd(lambda:dd(float)); sort_bev=dd(lambda:dd(float))   # база -> (сотрудник,вид) -> масса
for b,e,pos,m,d in press: press_bev[b][(e,disp(pos))]+=m
for b,e,raw,pos,m,d in sort_: sort_bev[b][(e,disp(pos))]+=m
BASES=sorted(set(otgr_base)|set(zpos_base)|set(press_base)|set(sort_base),
             key=lambda x:({"Кравцова":0,"Шоссейная":1,"Орёл Бурова":2}.get(x,9),x))

# ================= СТИЛИ =================
GREEN="1B6B3F"; HEAD="1B6B3F"; LIGHT="F5FAF6"; TOT="DDF0E4"
thin=Side(style="thin",color="CFE3D6"); B=Border(left=thin,right=thin,top=thin,bottom=thin)
wb=openpyxl.Workbook()
def title(ws,t,span):
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=span)
    c=ws.cell(1,1,t); c.font=Font(bold=True,size=15,color=GREEN); c.alignment=Alignment(horizontal="center")
    ws.merge_cells(start_row=2,start_column=1,end_row=2,end_column=span)
    s=ws.cell(2,1,f"ООО «Экоград» · период {LABEL}.2026"); s.font=Font(italic=True,size=10,color="666666"); s.alignment=Alignment(horizontal="center")
def hdr(ws,r,cols):
    for j,h in enumerate(cols,1):
        c=ws.cell(r,j,h); c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor=HEAD)
        c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); c.border=B
def put(ws,r,vals,tot=False,numfmt=None):
    for j,v in enumerate(vals,1):
        c=ws.cell(r,j,v); c.border=B
        if tot: c.font=Font(bold=True); c.fill=PatternFill("solid",fgColor=TOT)
        elif r%2==0: c.fill=PatternFill("solid",fgColor=LIGHT)
        if numfmt and j in numfmt: c.number_format=numfmt[j]

def band(ws,r,text,span=4):
    ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=span)
    c=ws.cell(r,1,text); c.font=Font(bold=True,color="FFFFFF",size=11); c.fill=PatternFill("solid",fgColor=GREEN)
    for j in range(1,span+1): ws.cell(r,j).border=B
    return r+1
def table(ws,r,headers,data,numfmt,total=None):
    hdr(ws,r,headers); r+=1
    for row in data: put(ws,r,row,numfmt=numfmt); r+=1
    if total is not None: put(ws,r,total,tot=True,numfmt=numfmt); r+=1
    return r

NF_KGS={2:'#,##0',3:'#,##0',4:'0.00'}
NF_KGT={2:'#,##0',3:'#,##0.000'}
NF_EMP={2:'#,##0',3:'#,##0.000',4:'#,##0'}

# ---------- ЛИСТ: СВОДКА ПО БАЗАМ ----------
ws=wb.active; ws.title="Сводка по базам"
title(ws,"СВОДКА ПО БАЗАМ",6); r=4
hdr(ws,r,["База","Закуп, кг","Закуп, ₽","Отгрузка, кг","Прессовка, кг","Сортировка, кг"]); r+=1
tot=[0,0,0,0,0]
for b in BASES:
    zk=sum(v[0] for v in zpos_base[b].values()); zs=sum(v[1] for v in zpos_base[b].values())
    og=sum(otgr_base[b].values()); pr=sum(press_base[b].values()); so=sum(sort_base[b].values())
    put(ws,r,[b,round(zk),round(zs),round(og),round(pr),round(so)],numfmt={2:'#,##0',3:'#,##0',4:'#,##0',5:'#,##0',6:'#,##0'}); r+=1
    tot=[tot[0]+zk,tot[1]+zs,tot[2]+og,tot[3]+pr,tot[4]+so]
put(ws,r,["ИТОГО"]+[round(x) for x in tot],tot=True,numfmt={2:'#,##0',3:'#,##0',4:'#,##0',5:'#,##0',6:'#,##0'})
ws.column_dimensions['A'].width=18
for col in "BCDEF": ws.column_dimensions[col].width=14

# ---------- ЛИСТ НА КАЖДУЮ БАЗУ ----------
press_em=dd(float); sort_em=dd(float)
for b,e,pos,m,d in press: press_em[e]+=m
for b,e,raw,pos,m,d in sort_: sort_em[e]+=m

def vyrabotka(ws,r,ttl,bev):
    """Группировка: сотрудник → его позиции (по убыв. массы) + подытог на сотрудника."""
    r=band(ws,r,ttl); hdr(ws,r,["Сотрудник","Вид продукции","Масса, кг","Масса, т"]); r+=1
    by_emp=dd(lambda:dd(float))
    for (e,vid),m in bev.items(): by_emp[e][vid]+=m
    for e in sorted(by_emp,key=lambda e:-sum(by_emp[e].values())):     # сотрудники по убыв. общей массы
        for j,(vid,m) in enumerate(sorted(by_emp[e].items(),key=lambda x:-x[1])):
            put(ws,r,[e if j==0 else "",vid,round(m),round(m/1000,3)],numfmt={3:'#,##0',4:'#,##0.000'}); r+=1
        et=sum(by_emp[e].values())
        put(ws,r,["",f"Итого {e}",round(et),round(et/1000,3)],tot=True,numfmt={3:'#,##0',4:'#,##0.000'}); r+=1
    tm=sum(bev.values())
    put(ws,r,["ВСЕГО","",round(tm),round(tm/1000,3)],tot=True,numfmt={3:'#,##0',4:'#,##0.000'}); r+=1
    return r+1

for base in BASES:
    ws=wb.create_sheet(base[:31])
    title(ws,f"БАЗА «{base.upper()}» · {LABEL}",4); r=4
    # Отгрузки (реальная сумма отгрузки, где известна; иначе оценка по ср. закуп. цене)
    if otgr_base[base]:
        r=band(ws,r,"ОТГРУЗКИ (покупателям)",5)
        items=sorted(otgr_base[base].items(),key=lambda x:-x[1]); data=[]; tsu=0.0; est=False
        for p,m in items:
            if otgr_real[base].get(p):
                s=otgr_sum[base][p]; pk=s/m if m else 0
            else:
                pk=price(p); s=m*pk; est=True
            data.append([p,round(m),round(m/1000,3),round(pk,2),round(s)]); tsu+=s
        tm=sum(otgr_base[base].values())
        r=table(ws,r,["Вид продукции","Вес, кг","Вес, т","Ср.цена ₽/кг","Сумма ₽"],data,
                {2:'#,##0',3:'#,##0.000',4:'#,##0.00',5:'#,##0'},
                total=["ИТОГО",round(tm),round(tm/1000,3),"",round(tsu)])
        if est:
            ws.cell(r,1,"* В исходниках цены отгрузки нет вообще: сумма — это НЕ выручка, а стоимость товара "
                        "по средней закупочной цене вида за неделю. Маржа по такой оценке всегда нулевая.").font=Font(italic=True,size=8,color="888888"); r+=1
        r+=1
    # Закуп по поставщикам (физлица свёрнуты в «ФЛ», кроме каналов транзит/брянск/шоссейная)
    if zsup_base[base]:
        r=band(ws,r,"ЗАКУП ПО ПОСТАВЩИКАМ")
        agg=dd(lambda:[0.0,0.0]); nfl=0
        for p,v in zsup_base[base].items():
            key=p if any(k in npos(p) for k in ("менеджер транзит","менеджер брянск","шоссейная")) else "ФЛ"
            if key=="ФЛ": nfl+=1
            agg[key][0]+=v[0]; agg[key][1]+=v[1]
        items=sorted(agg.items(),key=lambda x:-x[1][1])
        data=[[(f"ФЛ · {nfl} чел." if p=="ФЛ" else p),round(v[0]),round(v[1]),round(v[1]/v[0],2) if v[0] else 0] for p,v in items]
        tm=sum(v[0] for _,v in items); tsu=sum(v[1] for _,v in items)
        r=table(ws,r,["Поставщик","Масса, кг","Сумма, ₽","Ср. цена ₽/кг"],data,NF_KGS,
                total=["ИТОГО",round(tm),round(tsu),round(tsu/tm,2) if tm else 0]); r+=1
    # Закуп по позициям
    if zpos_base[base]:
        r=band(ws,r,"ЗАКУП ПО ПОЗИЦИЯМ")
        items=sorted(zpos_base[base].items(),key=lambda x:-x[1][0])
        data=[[p,round(v[0]),round(v[1]),round(v[1]/v[0],2) if v[0] else 0] for p,v in items]
        tm=sum(v[0] for _,v in items); tsu=sum(v[1] for _,v in items)
        r=table(ws,r,["Вид продукции","Масса, кг","Сумма, ₽","Ср. цена ₽/кг"],data,NF_KGS,
                total=["ИТОГО",round(tm),round(tsu),round(tsu/tm,2) if tm else 0]); r+=1
    # Прессовка — сотрудник → позиции
    if press_bev[base]:
        r=vyrabotka(ws,r,"ВЫРАБОТКА — ПРЕССОВКА (сотрудник → позиции)",press_bev[base])
    # Сортировка — сотрудник → позиции
    if sort_bev[base]:
        r=vyrabotka(ws,r,"ВЫРАБОТКА — СОРТИРОВКА (сотрудник → позиции)",sort_bev[base])
    ws.column_dimensions['A'].width=24
    for col in "BCDE": ws.column_dimensions[col].width=14
    ws.column_dimensions['B'].width=18

# ---------- ЛИСТ: РЕЙТИНГ (сотрудник × вид продукции, по убыванию массы) ----------
ws=wb.create_sheet("Рейтинг сотрудников")
title(ws,"РЕЙТИНГ СОТРУДНИКОВ — ПО ВИДАМ ПРОДУКЦИИ (вся неделя, все базы)",6); r=4
ev=dd(float)                                            # (сотрудник, вид, операция) -> масса
for b,e,vid,m,d in press: ev[(e,disp(vid),"прессовка")]+=m
for b,e,raw,vid,m,d in sort_: ev[(e,disp(vid),"сортировка")]+=m
rows_ev=sorted(ev.items(),key=lambda x:-x[1])           # по убыванию массы
hdr(ws,r,["Место","Сотрудник","Вид продукции","Операция","Масса, кг","Масса, т"]); hr0=r; r+=1; first=r
for i,((e,vid,op),m) in enumerate(rows_ev,1):
    put(ws,r,[i,e,vid,op,round(m),round(m/1000,3)],numfmt={5:'#,##0',6:'#,##0.000'}); r+=1
last=r-1
ws.column_dimensions['A'].width=7; ws.column_dimensions['B'].width=24
ws.column_dimensions['C'].width=18; ws.column_dimensions['D'].width=13
for col in "EF": ws.column_dimensions[col].width=13
# диаграмма: топ-15 строк по массе (сотрудник · вид)
topn=min(15,last-first+1)
if topn>0:
    ch=BarChart(); ch.type="bar"; ch.title="Топ-15: сотрудник · вид, кг"; ch.legend=None; ch.height=12; ch.width=18
    ch.add_data(Reference(ws,min_col=5,min_row=hr0,max_row=hr0+topn),titles_from_data=True)
    ch.set_categories(Reference(ws,min_col=2,max_col=3,min_row=first,max_row=first+topn-1))
    ws.add_chart(ch,"H4")

wb.save(OUT)
print("Сохранено:", OUT)
print("базы:", BASES)
print(f"закуп:{len(zakup)} отгрузки:{len(otgruz)} прессовка:{len(press)} сортировка:{len(sort_)}")
print(f"отброшено: скрытых блоков {SKIP_HID}, дублей {DROP['дубль']}, строк вне периода {DROP['чужой день']}")
_d=sorted({d for *_,d in press}|{d for *_,d in sort_}|{d for *_,d in zakup})
print("даты строк, вошедших в отчёт:", _d)
