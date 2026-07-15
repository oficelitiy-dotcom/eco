# -*- coding: utf-8 -*-
"""формирование цен → новый файл: шапка поставщика + транзит-цены из приложения + пересчёт."""
import re, os, openpyxl, unicodedata
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

DL=os.path.expanduser("~/Downloads")
DATE="13.07.2026"; NDS=1.22; DEFER_RATE=0.36; EXP=0.13  # доп. расходы ₽/кг везде
SRC=[x for x in os.listdir(DL) if x.endswith('.xlsx') and unicodedata.normalize('NFC',x)=='формирование цен.xlsx'][0]
SRC=os.path.join(DL,SRC)
OUT=os.path.join(DL,f"формирование цен (с оплатой) {DATE}.xlsx")
PAGE="/Users/mac/Desktop/eco/src/app/office/page.tsx"
PAPER={"картон","тюк картон","архив","книга","газета"}  # макулатура — без НДС
NONDS_SHEETS={"база орел","база кварцова"}  # базы — все позиции без НДС

def npb(s): return re.sub(r'\s+',' ',(str(s) or '').strip().lower().replace('ё','е'))
def pnum(s):
    if s is None: return None
    if isinstance(s,(int,float)): return float(s)
    t=str(s).replace('%','').replace('\xa0','').replace(' ','').replace(',','.')
    try: return float(t)
    except: return None

# --- транзит из приложения ---
tsv=re.search(r"const DEFAULT_PRICING_TSV = `(.*?)`",open(PAGE,encoding="utf-8").read(),re.S).group(1)
T={}
for l in tsv.strip().split("\n"):
    p=l.split("\t")
    if len(p)>=4: T[(npb(p[0]),npb(p[1]))]=pnum(p[3])
PM={"картон":"тюк картон","ящик рр":"пп ящик","пэт бутылка":"пэт","биг-беги 2":"биг бег 2","биг-беги 4":"биг бег 4"}
BM={"бумкарт":"тд бумкард"}
def transit(zav,syr):
    return T.get((BM.get(npb(zav),npb(zav)), PM.get(npb(syr),npb(syr))))

# --- справочник поставщиков для шапки ---
dirws=openpyxl.load_workbook(os.path.join(DL,"Покупатели-поставщики.xlsx"),data_only=True)["Поставщики"]
SUP=[]
for r in dirws.iter_rows(values_only=True):
    if r and r[0] and str(r[0]).strip()!="Название компании":
        SUP.append(dict(name=str(r[0]).strip(),contact=str(r[1] or '').strip(),sells=str(r[2] or '').strip(),
                        pay=str(r[3] or '').strip(),phone=str(r[4] or '').strip()))
def match_supplier(sheet):
    """Только надёжное совпадение по подстроке (самое длинное)."""
    sn=npb(sheet); best=None; bl=0
    for s in SUP:
        nm=npb(s['name'])
        if nm and (nm in sn or sn in nm) and len(nm)>bl:
            best=s; bl=len(nm)
    return best
def fmt_phone(p):
    d=re.sub(r'\D','',str(p or ''))
    if len(d)==11: return f"+7 ({d[1:4]}) {d[4:7]}-{d[7:9]}-{d[9:]}"
    return str(p) if str(p or '').strip() else '—'
def fmt_pay(p):
    return str(p) if str(p or '').strip() else '—'

# --- срок оплаты по заводу (из справочника покупателей) ---
buyws=openpyxl.load_workbook(os.path.join(DL,"Покупатели-поставщики.xlsx"),data_only=True)["Покупатели"]
buy_rows=[list(r) for r in buyws.iter_rows(values_only=True) if r and r[0]]
bhdr=buy_rows[0] if buy_rows else []
srok_col=next((i for i,h in enumerate(bhdr) if h and 'срок' in str(h).lower()), 2)  # ищем «Срок оплаты» по заголовку
BUYTERM={}
for r in buy_rows[1:]:
    if str(r[0]).strip()!="Название компании" and srok_col<len(r) and r[srok_col] is not None:
        BUYTERM[npb(r[0])]=pnum(r[srok_col])
SROK_OVERRIDE={"экопласт":5,"техинвест":30,"омп":30,"дпл":14,"рустара":30,"метапласт":14}  # сроки оплаты заводов (кал.дн)
def srok(zav):
    z=npb(zav)
    if not z: return None
    for k,d in SROK_OVERRIDE.items():
        if k in z: return d
    for name,days in BUYTERM.items():
        if name in z or z in name: return int(days) if days is not None else None
    return None

# --- обновлённая логистика/вес из файла "цены логистики для поставщиков" ---
LOG={}
try:
    lf=[x for x in os.listdir(DL) if unicodedata.normalize('NFC',x)=='цены логистики для поставщиков.xlsx'][0]
    lwb=openpyxl.load_workbook(os.path.join(DL,lf),data_only=True)
    for lsh in lwb.sheetnames:
        for lr in lwb[lsh].iter_rows(values_only=True):
            if lr and lr[0] and lr[1] and npb(lr[0])!="сырьё" and pnum(lr[2] if len(lr)>2 else None) is not None:
                LOG[(npb(lsh),npb(lr[0]),npb(lr[1]))]=(pnum(lr[2]), pnum(lr[3] if len(lr)>3 else None))
    print("логистика загружена:", len(LOG), "строк")
except Exception as e:
    print("лог-файл не загружен:", e)

# --- ручная корректировка вес/логистика (приоритет выше LOG) из файла-корректировки ---
CORR={}
try:
    cwb=openpyxl.load_workbook(os.path.join(DL,"формирование цен корректировка.xlsx"),data_only=True)
    for csh in cwb.sheetnames:
        for r in range(7,32):
            syr=cwb[csh].cell(r,1).value
            if syr and cwb[csh].cell(r,3).value is not None:
                CORR[(npb(csh),npb(syr))]=(pnum(cwb[csh].cell(r,6).value), pnum(cwb[csh].cell(r,7).value), pnum(cwb[csh].cell(r,5).value), pnum(cwb[csh].cell(r,4).value), str(cwb[csh].cell(r,2).value or '').strip())
    print("корректировка (вес/лог/дельта/маржа/завод) загружена:", len(CORR), "строк")
except Exception as e:
    print("файл-корректировка не загружен:", e)

# --- стили ---
GREEN="1B6B3F"; DGREEN="14502B"; HEADBG="DDF0E4"; INFOBG="EAF6EE"; LIGHT="F5FAF6"; YEL="FFFDE7"; MISS="FFE7E0"
thin=Side(style="thin",color="CFE3D6"); B=Border(left=thin,right=thin,top=thin,bottom=thin)
COLS=["Сырьё","Завод","Срок оплаты, дн","Цена транзита, ₽/кг","Маржа","Дельта","Вес загрузки, кг","Логистика рейс, ₽",
      "Логистика, ₽/кг","Доп. расходы, ₽/кг","Закупка без НДС, ₽/кг","Закупка с НДС, ₽/кг",
      "Факт оплата с НДС, ₽","Пост оплата с НДС, ₽","Факт оплата без НДС, ₽","Пост оплата без НДС, ₽"]
NCOL=len(COLS)

inwb=openpyxl.load_workbook(SRC,data_only=True)
owb=openpyxl.Workbook(); owb.remove(owb.active)
report=[]
for sh in inwb.sheetnames:
    rows=[list(r) for r in inwb[sh].iter_rows(values_only=True)]
    hi=next((i for i,r in enumerate(rows) if r and any(c and 'цена от офиса' in str(c).lower() for c in r)),None)
    if hi is None: continue
    H=rows[hi]
    def col(name,excl=None):
        for j,c in enumerate(H):
            if c and name in str(c).lower() and (excl is None or excl not in str(c).lower()): return j
        return None
    c_zav=col('завод'); c_of=col('цена от офиса'); c_mar=col('маржа'); c_del=col('дельта')
    c_ves=col('вес'); c_log=col('логистика','итого')
    c_bez=None
    for j,c in enumerate(H):
        if c and 'итог' in str(c).lower() and 'с нд' not in str(c).lower() and 'логист' not in str(c).lower(): c_bez=j
    c_snds=col('с нд')
    ws=owb.create_sheet(title=re.sub(r'[\[\]\:\*\?\/\\]',' ',sh)[:31])
    # ── ШАПКА ──
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=NCOL)
    c=ws.cell(1,1,f"ПОСТАВЩИК / НАПРАВЛЕНИЕ:  {sh.strip()}")
    c.font=Font(bold=True,size=13,color="FFFFFF"); c.fill=PatternFill("solid",fgColor=GREEN)
    c.alignment=Alignment(horizontal="left",vertical="center"); ws.row_dimensions[1].height=24
    sp=match_supplier(sh)
    # «принимает» — из самой таблицы листа (всегда точно)
    syr_list=[]
    for row in rows[hi+1:]:
        if row and row[0] and str(row[0]).strip():
            nm=str(row[0]).strip().lower()
            if nm not in syr_list: syr_list.append(nm)
    prinimaet=", ".join(dict.fromkeys(syr_list)) if syr_list else "—"
    def info(r0,c0,label,value,vspan):
        lc=ws.cell(r0,c0,label); lc.font=Font(bold=True,size=10,color=DGREEN); lc.fill=PatternFill("solid",fgColor=INFOBG)
        lc.border=B; lc.alignment=Alignment(horizontal="right",vertical="center")
        ws.merge_cells(start_row=r0,start_column=c0+1,end_row=r0,end_column=c0+vspan)
        vc=ws.cell(r0,c0+1,value); vc.font=Font(size=10); vc.border=B
        vc.alignment=Alignment(horizontal="left",vertical="center")
        for cc in range(c0+2,c0+1+vspan): ws.cell(r0,cc).border=B
    CONTACT_OVERRIDE={"тарас":"Павел","чп":"Антон","аня":"Анна","саб курск":"Владимир"}  # явные контакты по листу
    if npb(sh) in CONTACT_OVERRIDE:
        contact = CONTACT_OVERRIDE[npb(sh)]
    else:
        contact = (sp['contact'].strip() if (sp and sp.get('contact')) else "")
        if not contact:   # фолбэк: имя из первого слова направления (если это имя, а не БАЗА/ЧП/ИП…)
            w=re.split(r'[\s,\.]+', sh.strip())[0]
            contact = w.capitalize() if npb(w) not in ("база","чп","ип","ооо","тд","саб","оао","зао") else "—"
        contact = contact or "—"
    info(2,1,"Направление", sh.strip(), 3)
    info(2,5,"Контакт", contact, 3)
    info(2,9,"Телефон", fmt_phone(sp['phone']) if sp else "—", 3)
    info(3,1,"Оплата", fmt_pay(sp['pay']) if sp else "—", 3)
    info(3,5,"Дата", DATE, 3)
    info(4,1,"Принимает", prinimaet, 15)
    HR=6
    SROKBG="FFB84D"  # оранжевая подсветка колонки срока оплаты (теперь C)
    for j,h in enumerate(COLS,1):
        cc=ws.cell(HR,j,h); cc.font=Font(bold=True,size=9,color="FFFFFF")
        cc.fill=PatternFill("solid",fgColor=(SROKBG if j==3 else GREEN))
        cc.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); cc.border=B
    r=HR+1
    nmatch=0
    for row in rows[hi+1:]:
        syr=row[0] if row else None
        if not syr or not str(syr).strip(): continue
        zav=str(row[c_zav]).strip() if (c_zav is not None and row[c_zav]) else ""
        of0=pnum(row[c_of]); mar=pnum(row[c_mar]) or 0; dl=pnum(row[c_del]) or 0
        if npb(syr)=="стрейч": dl=1   # дельта на стрейч +1 ₽
        if npb(syr).startswith("стрейч") and zav: zav="ИП Фиалкаускас"  # стрейч у всех — завод Фиалкаускас
        if npb(zav)=="ббф": dl=0.04; mar=0.55   # ББФ: дельта 0,04, маржа 0,55
        if "фиалк" in npb(zav): dl=0   # Фиалкаускас — без дельты
        ves=pnum(row[c_ves]); log=pnum(row[c_log])
        # обновлённая логистика/вес из файла "цены логистики"
        k=(npb(sh),npb(syr),npb(zav))
        if k in LOG:
            lv,ll=LOG[k]
            if lv is not None: ves=lv
            if ll is not None: log=ll
        if npb(syr)=="газета" and not log: log=35000   # логистика газеты, где пусто
        ck=(npb(sh),npb(syr))   # ручная корректировка вес/лог/дельта/маржа/завод (приоритет выше всего)
        if ck in CORR:
            cv,cl,cd,cm,cz=CORR[ck]
            if cv is not None: ves=cv
            log=cl   # логистика из (4) как есть (включая пусто/0)
            if cd is not None: dl=cd
            if cm is not None: mar=cm
            if cz: zav=cz
        tr=transit(zav,syr)
        matched = tr is not None
        if matched: nmatch+=1
        office = tr if matched else of0
        is_paper = npb(syr) in PAPER or npb(sh) in NONDS_SHEETS
        sd=srok(zav)   # срок оплаты завода (новая колонка C)
        # входные колонки: A сырьё, B завод, C СРОК, D транзит, E маржа, F дельта, G вес, H лог.рейс
        vals=[str(syr).strip(), zav, sd, round(office,2) if office is not None else None, mar, dl,
              int(ves) if ves else None, int(log) if log else None]
        for j,v in enumerate(vals,1):
            cell=ws.cell(r,j,v); cell.border=B
            if j in (4,5,6) and isinstance(v,(int,float)): cell.number_format='#,##0.00'
            if j in (7,8) and v is not None: cell.number_format='#,##0'
            if j==3:  # СРОК — оранжевая подсветка (новая колонка)
                cell.number_format='0'; cell.fill=PatternFill("solid",fgColor="FFE8CC"); cell.font=Font(bold=True,color="B25A00")
            elif j==4 and not matched: cell.fill=PatternFill("solid",fgColor=MISS)  # транзит не найден
            elif r%2==0: cell.fill=PatternFill("solid",fgColor=LIGHT)
        # ── расчётные колонки = живые формулы (I лог/кг, K без НДС, L с НДС) ──
        ws.cell(r,9).value=f'=IF(N(G{r})=0,0,H{r}/G{r})'          # I: логистика ₽/кг = рейс(H) ÷ вес(G)
        ws.cell(r,10).value=EXP                                   # J: доп. расходы ₽/кг (вход)
        ws.cell(r,11).value=f'=D{r}-N(E{r})-N(F{r})-N(I{r})-N(J{r})'  # K: без НДС = транзит(D)−маржа−дельта−лог/кг−доп.расх
        ws.cell(r,12).value=(None if is_paper else f'=K{r}*{NDS}')   # L: с НДС = без НДС × 1,22
        for j in (9,10,11,12):
            c2=ws.cell(r,j); c2.border=B
            c2.number_format='#,##0.0000' if j==9 else '#,##0.00'
            if r%2==0: c2.fill=PatternFill("solid",fgColor=LIGHT)
            if j in (11,12): c2.font=Font(bold=True)
        # ── оплата: M факт с НДС / N пост с НДС / O факт без НДС / P пост без НДС (срок = C) ──
        ws.cell(r,13).value=f'=IF(L{r}="",K{r},L{r})*(1-{DEFER_RATE}/365*N(C{r}))'  # факт с НДС = база×(1−%)
        ws.cell(r,14).value=f'=IF(L{r}="",K{r},L{r})'                       # пост с НДС = база
        ws.cell(r,15).value=f'=K{r}*(1-{DEFER_RATE}/365*N(C{r}))'           # факт без НДС = без НДС×(1−%)
        ws.cell(r,16).value=f'=K{r}'                                        # пост без НДС = без НДС
        for j in (13,14,15,16):
            c2=ws.cell(r,j); c2.border=B; c2.number_format='#,##0.00'
            if r%2==0: c2.fill=PatternFill("solid",fgColor=LIGHT)
            if j in (14,16): c2.font=Font(bold=True)
        r+=1
    # ── легенда формул (под таблицей) ──
    lr=r+1
    ws.merge_cells(start_row=lr,start_column=1,end_row=lr,end_column=NCOL)
    lc=ws.cell(lr,1,"ФОРМУЛЫ — входные колонки (Срок C, Транзит D, Маржа E, Дельта F, Вес G, Логистика рейс H, Доп. расходы J) меняются вручную, остальное пересчитается само:")
    lc.font=Font(bold=True,size=9,color="FFFFFF"); lc.fill=PatternFill("solid",fgColor=GREEN)
    lc.alignment=Alignment(horizontal="left",vertical="center"); ws.row_dimensions[lr].height=20
    legend=[
      "I · Логистика ₽/кг  =  Логистика рейс (H) ÷ Вес (G)",
      "K · Закупка без НДС  =  Транзит (D) − Маржа (E) − Дельта (F) − Логистика ₽/кг (I) − Доп. расходы (J)",
      "L · Закупка с НДС  =  Закупка без НДС (K) × 1,22    (макулатура — без НДС)",
      "M · Факт оплата с НДС  =  Закупка с НДС (L) × ( 1 − 0,36 ÷ 365 × Срок C )  (оплата сразу после получения акта от завода)",
      "N · Пост оплата с НДС  =  Закупка с НДС (L)  (оплата по сроку отсрочки, базовая цена)",
      "O · Факт оплата без НДС  =  Закупка без НДС (K) × ( 1 − 0,36 ÷ 365 × Срок C )",
      "P · Пост оплата без НДС  =  Закупка без НДС (K)",
    ]
    for i,t in enumerate(legend,1):
        ws.merge_cells(start_row=lr+i,start_column=1,end_row=lr+i,end_column=NCOL)
        c=ws.cell(lr+i,1,"    "+t); c.font=Font(size=9,color="2F4F3A")
        c.fill=PatternFill("solid",fgColor=INFOBG); c.alignment=Alignment(horizontal="left",vertical="center")
    ws.column_dimensions['A'].width=16; ws.column_dimensions['B'].width=16
    for ccol in "CDEFGHIJKLMNOP": ws.column_dimensions[ccol].width=13
    ws.freeze_panes=f"A{HR+1}"
    report.append((sh.strip(), nmatch, sp['name'] if sp else "—"))

owb.calculation.fullCalcOnLoad = True   # Excel пересчитает все формулы при открытии (иначе K–P пустые)
owb.save(OUT)
print("Сохранено:", OUT)
print("\nЛист · транзит-строк · поставщик-в-шапке:")
for s,n,sup in report: print(f"  {s:30} {n:2} · {sup}")
