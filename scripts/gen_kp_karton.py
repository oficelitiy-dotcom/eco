# -*- coding: utf-8 -*-
"""Коммерческое предложение ООО «Экоград» → «Брянский картон» на фирменном бланке.
Красивое КП, строго 1 страница А4."""
import os
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TMP = "/tmp/ecograd_kp"; os.makedirs(TMP, exist_ok=True)
DESK = "/Users/mac/Desktop/eco"
DOWN = "/Users/mac/Downloads"
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FR = "/System/Library/Fonts/Supplemental/Arial.ttf"
GREEN = (39, 152, 88); DGREEN = (20, 96, 55); GRAY = (90, 90, 90)
REAL_LOGO = "/Users/mac/Desktop/Логотип Экограда/ecologo.png"

# ---------- ШАПКА ----------
def make_header(path, W=2000, H=470):
    img = Image.new("RGB", (W, H), (255,255,255)); d = ImageDraw.Draw(img)
    logo = Image.open(REAL_LOGO).convert("RGBA")
    lw, lh = logo.size; nh = 380; nw = int(lw*nh/lh)
    logo = logo.resize((nw, nh), Image.LANCZOS)
    img.paste(logo, (50, 30), logo)
    tx = 50 + nw + 60
    fbig = ImageFont.truetype(FB, 60); fsub = ImageFont.truetype(FR, 42)
    d.text((tx, 90),  "Общество с ограниченной", font=fbig, fill=DGREEN)
    d.text((tx, 162), "ответственностью «Экоград»", font=fbig, fill=DGREEN)
    d.text((tx, 252), "сбор вторсырья:", font=fsub, fill=GRAY)
    d.text((tx, 304), "макулатура · полиэтилен", font=fsub, fill=GRAY)
    d.rectangle([50, H-58, W-50, H-44], fill=GREEN)
    d.rectangle([50, H-38, W-50, H-32], fill=DGREEN)
    img.save(path)

# ---------- СЛИМ-ПОЛОСА РЕКВИЗИТОВ ----------
def make_reqs_strip(path, W=2000, H=180):
    img = Image.new("RGB", (W, H), (255,255,255)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FR, 34); DARK = (50,50,50)
    lines = [
        "241004, г. Брянск, проспект Московский, д. 106, офис 513   ·   тел.: +7 (4832) 37-75-56   ·   ecograd32@mail.ru",
        "ИНН 3257071351   ·   КПП 325701001   ·   ОГРН 1193256007482",
        "р/с 40702810602350004167 в ПАО «БАНК УРАЛСИБ»   ·   БИК 044525787   ·   к/с 30101810100000000787",
    ]
    y = 14
    for ln in lines:
        d.text(((W-d.textlength(ln, font=f))//2, y), ln, font=f, fill=DARK); y += 50
    img.save(path)

head_p = f"{TMP}/header.png"; strip_p = f"{TMP}/reqs_strip.png"
make_header(head_p); make_reqs_strip(strip_p)

# ---------- ХЕЛПЕРЫ ----------
def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'),'clear'); shd.set(qn('w:fill'),color)
    tcPr.append(shd)

def set_table_borders(table, color="CFE3D6", sz=8):
    tblPr = table._tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'),'single'); e.set(qn('w:sz'),str(sz))
        e.set(qn('w:space'),'0'); e.set(qn('w:color'),color)
        b.append(e)
    tblPr.append(b)

def set_cell_margins(cell, t=70, b=70, l=150, r=150):
    tcPr = cell._tc.get_or_add_tcPr(); m = OxmlElement('w:tcMar')
    for tag,val in (('top',t),('bottom',b),('left',l),('right',r)):
        n = OxmlElement(f'w:{tag}'); n.set(qn('w:w'),str(val)); n.set(qn('w:type'),'dxa'); m.append(n)
    tcPr.append(m)

# ======================= ДОКУМЕНТ =======================
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.paragraph_format.space_after = Pt(2); st.paragraph_format.line_spacing = 1.0
sec = doc.sections[0]
sec.top_margin = Cm(1.0); sec.bottom_margin = Cm(0.8)
sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.0)

# --- Шапка-логотип ---
lg = doc.add_paragraph(); lg.alignment = WD_ALIGN_PARAGRAPH.CENTER
lg.paragraph_format.space_after = Pt(4)
lg.add_run().add_picture(head_p, width=Cm(17))
# --- Реквизиты слим-полоса ---
rq = doc.add_paragraph(); rq.alignment = WD_ALIGN_PARAGRAPH.CENTER
rq.paragraph_format.space_after = Pt(8)
rq.add_run().add_picture(strip_p, width=Cm(17))

# --- Адресат (справа) ---
addr = doc.add_paragraph(); addr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
addr.paragraph_format.space_after = Pt(10)
ar = addr.add_run("Руководителю предприятия\n«Брянский картон»")
ar.font.size = Pt(12)

# --- Заголовок ---
t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_after = Pt(1)
r = t.add_run("КОММЕРЧЕСКОЕ ПРЕДЛОЖЕНИЕ"); r.bold = True; r.font.size = Pt(22)
r.font.color.rgb = RGBColor(0x14, 0x60, 0x37)
sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
rs = sub.add_run("закупка картона · самовывоз нашим транспортом"); rs.italic = True
rs.font.size = Pt(11.5); rs.font.color.rgb = RGBColor(0x5a,0x5a,0x5a)
sub.paragraph_format.space_after = Pt(12)

# --- Вступление ---
def body(text, after=8, size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = doc.add_paragraph(); p.alignment = align
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.first_line_indent = Cm(0.8)
    rr = p.add_run(text); rr.font.size = Pt(size)
    return p

body("Уважаемые коллеги!", after=8, align=WD_ALIGN_PARAGRAPH.LEFT)
body("Компания ООО «Экоград» уже более шести лет работает с вторичным сырьём по всей "
     "России и наладила эффективное снабжение отечественных заводов. Приглашаем вас "
     "к взаимовыгодному сотрудничеству по вывозу вашего сырья — картона.")

# --- Блок с ценами ---
ct = doc.add_paragraph(); ct.alignment = WD_ALIGN_PARAGRAPH.LEFT
ct.paragraph_format.space_after = Pt(4)
cr = ct.add_run("Наши закупочные цены"); cr.bold = True; cr.font.size = Pt(13)
cr.font.color.rgb = RGBColor(0x14, 0x60, 0x37)

tbl = doc.add_table(rows=0, cols=2); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
set_table_borders(tbl, color="CFE3D6", sz=8)

# заголовок таблицы
hcells = tbl.add_row().cells
h0 = hcells[0]; h1 = hcells[1]
h0.width = Cm(12.5); h1.width = Cm(4.5)
for c, txt, al in ((h0, "Условие оплаты", WD_ALIGN_PARAGRAPH.LEFT),
                   (h1, "Цена, ₽/кг", WD_ALIGN_PARAGRAPH.CENTER)):
    shade(c, "146037"); set_cell_margins(c); c.vertical_alignment = VA.CENTER
    pp = c.paragraphs[0]; pp.alignment = al
    rr = pp.add_run(txt); rr.bold = True; rr.font.size = Pt(11.5)
    rr.font.color.rgb = RGBColor(0xFF,0xFF,0xFF)

# строки-варианты
OPTS = [
    ("Отсрочка платежа 30 календарных дней", "12,50", "F3F9F5"),
    ("Фактическая оплата после получения акта приёмки от завода", "12,00", "FFFFFF"),
]
for cond, price, fill in OPTS:
    cells = tbl.add_row().cells
    c0, c1 = cells[0], cells[1]
    c0.width = Cm(12.5); c1.width = Cm(4.5)
    for ci in (c0, c1):
        set_cell_margins(ci); ci.vertical_alignment = VA.CENTER; shade(ci, fill)
    r0 = c0.paragraphs[0].add_run(cond); r0.font.size = Pt(12)
    c1.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = c1.paragraphs[0].add_run(price); r1.bold = True; r1.font.size = Pt(15)
    r1.font.color.rgb = RGBColor(0x14, 0x60, 0x37)

note = doc.add_paragraph(); note.paragraph_format.space_before = Pt(4)
note.paragraph_format.space_after = Pt(10)
nr = note.add_run("Цена указана с места. Вывоз — нашим транспортом и за наш счёт.\n"
                  "Оплата — наличным или безналичным расчётом.")
nr.italic = True; nr.font.size = Pt(10.5); nr.font.color.rgb = RGBColor(0x5a,0x5a,0x5a)

# --- Заключение ---
body("Наша компания заинтересована в установлении прочных и долгосрочных деловых "
     "отношений. Готовы обсудить объёмы, график вывоза и оформить договор в удобные "
     "для вас сроки.", after=6)

# --- Подпись ---
for _ in range(1): doc.add_paragraph("").paragraph_format.space_after = Pt(0)
sig = doc.add_paragraph(); sig.paragraph_format.space_before = Pt(6)
sig.paragraph_format.tab_stops.add_tab_stop(Cm(16.8), WD_ALIGN_PARAGRAPH.RIGHT)
srun = sig.add_run("Генеральный директор ООО «Экоград»")
srun.font.size = Pt(12)
sig.add_run("\t_____________ / А. С. Щемелинин /").font.size = Pt(12)
mp = doc.add_paragraph(); mp.paragraph_format.space_before = Pt(8)
mp.add_run("М.П.").font.size = Pt(12)

for out in (f"{DESK}/Коммерческое предложение — Брянский картон.docx",
            f"{DOWN}/Коммерческое предложение — Брянский картон.docx"):
    doc.save(out)
    print("Сохранено:", out)
