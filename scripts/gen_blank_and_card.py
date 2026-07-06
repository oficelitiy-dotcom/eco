# -*- coding: utf-8 -*-
"""Фирменный бланк Экоград (пустой) + Карточка предприятия на бланке."""
import os
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

TMP = "/tmp/ecograd_blank"; os.makedirs(TMP, exist_ok=True)
DESK = "/Users/mac/Desktop/eco"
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

# ---------- ФУТЕР С РЕКВИЗИТАМИ ----------
def make_footer(path, W=2000, H=320):
    img = Image.new("RGB", (W, H), (255,255,255)); d = ImageDraw.Draw(img)
    d.rectangle([40, 10, W-40, 24], fill=GREEN)
    d.rectangle([40, 30, W-40, 36], fill=DGREEN)
    fhead = ImageFont.truetype(FB, 40); f = ImageFont.truetype(FR, 33)
    DARK = (45,45,45)
    t = "РЕКВИЗИТЫ ООО «ЭКОГРАД»"
    d.text(((W - d.textlength(t, font=fhead))//2, 56), t, font=fhead, fill=DGREEN)
    lines = [
        "241004, г. Брянск, проспект Московский, д. 106, офис 513   ·   e-mail: ecograd32@mail.ru   ·   тел.: +7 (4832) 37-75-56",
        "ИНН 3257071351   ·   КПП 325701001   ·   ОГРН 1193256007482",
        "р/с 40702810602350004167 в ПАО «БАНК УРАЛСИБ»   ·   БИК 044525787   ·   к/с 30101810100000000787",
    ]
    y = 120
    for ln in lines:
        d.text(((W-d.textlength(ln, font=f))//2, y), ln, font=f, fill=DARK); y += 58
    img.save(path)

# ---------- СЛИМ-ПОЛОСА РЕКВИЗИТОВ (для бланка, без громоздкого заголовка) ----------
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

head_p = f"{TMP}/header.png"; foot_p = f"{TMP}/footer.png"; strip_p = f"{TMP}/reqs_strip.png"
make_header(head_p); make_footer(foot_p); make_reqs_strip(strip_p)

def setup_section(doc, reqs="top"):
    """reqs: 'top' — полоса реквизитов под логотипом; 'none' — без полосы."""
    sec = doc.sections[0]
    sec.top_margin = Cm(4.6); sec.bottom_margin = Cm(0.8)   # верх — под шапку-логотип
    sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.0)
    sec.header_distance = Cm(0.5); sec.footer_distance = Cm(0.5)
    hdr = sec.header; hdr.is_linked_to_previous = False
    hp = hdr.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.add_run().add_picture(head_p, width=Cm(17))
    if reqs == "top":
        rp = doc.add_paragraph(); rp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rp.paragraph_format.space_after = Pt(6)
        rp.add_run().add_picture(foot_p, width=Cm(17))

def base_doc(reqs="top"):
    doc = Document()
    st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
    st.paragraph_format.space_after = Pt(2); st.paragraph_format.line_spacing = 1.0
    setup_section(doc, reqs)
    return doc

def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'),'clear'); shd.set(qn('w:fill'),color)
    tcPr.append(shd)

# ======================= 1) ПУСТОЙ ФИРМЕННЫЙ БЛАНК (всё в теле) =======================
doc = Document()
stb = doc.styles["Normal"]; stb.font.name = "Times New Roman"; stb.font.size = Pt(12)
stb.paragraph_format.line_spacing = 1.0
secb = doc.sections[0]
secb.top_margin = Cm(1.0); secb.bottom_margin = Cm(1.2)
secb.left_margin = Cm(2.0); secb.right_margin = Cm(2.0)
# логотип
lgb = doc.add_paragraph(); lgb.alignment = WD_ALIGN_PARAGRAPH.CENTER
lgb.paragraph_format.space_after = Pt(4)
lgb.add_run().add_picture(head_p, width=Cm(17))
# реквизиты сверху (слим-полоса)
rqb = doc.add_paragraph(); rqb.alignment = WD_ALIGN_PARAGRAPH.CENTER
rqb.paragraph_format.space_after = Pt(2)
rqb.add_run().add_picture(strip_p, width=Cm(17))
# место под текст письма
for _ in range(2): doc.add_paragraph("")
ph = doc.add_paragraph(); ph.alignment = WD_ALIGN_PARAGRAPH.CENTER
rr = ph.add_run("[ место для текста документа ]"); rr.italic = True
rr.font.color.rgb = RGBColor(0xB0,0xB0,0xB0)
# подпись руководителя
for _ in range(6): doc.add_paragraph("")
s1 = doc.add_paragraph()
s1.add_run("Генеральный директор\nООО «Экоград»            _________________ / А. С. Щемелинин /")
s2 = doc.add_paragraph(); s2.paragraph_format.space_before = Pt(6)
s2.add_run("М.П.")
doc.save(f"{DESK}/Фирменный_бланк_Экоград.docx")
print("Сохранён бланк")

# ======================= 2) КАРТОЧКА ПРЕДПРИЯТИЯ =======================
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as VA

def set_table_borders(table, color="CFE3D6", sz=8):
    tblPr = table._tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'),'single'); e.set(qn('w:sz'),str(sz))
        e.set(qn('w:space'),'0'); e.set(qn('w:color'),color)
        b.append(e)
    tblPr.append(b)

def set_cell_margins(cell, t=55, b=55, l=130, r=130):
    tcPr = cell._tc.get_or_add_tcPr(); m = OxmlElement('w:tcMar')
    for tag,val in (('top',t),('bottom',b),('left',l),('right',r)):
        n = OxmlElement(f'w:{tag}'); n.set(qn('w:w'),str(val)); n.set(qn('w:type'),'dxa'); m.append(n)
    tcPr.append(m)

# КАРТОЧКА: всё в теле документа (без колонтитулов), чтобы видно в любом Word
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.paragraph_format.space_after = Pt(2); st.paragraph_format.line_spacing = 1.0
sec = doc.sections[0]
sec.top_margin = Cm(1.0); sec.bottom_margin = Cm(1.0)
sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.0)
# логотип-шапка прямо в тексте
lg = doc.add_paragraph(); lg.alignment = WD_ALIGN_PARAGRAPH.CENTER
lg.paragraph_format.space_after = Pt(8)
lg.add_run().add_picture(head_p, width=Cm(17))

t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = t.add_run("КАРТОЧКА ПРЕДПРИЯТИЯ"); r.bold = True; r.font.size = Pt(20)
r.font.color.rgb = RGBColor(0x14, 0x60, 0x37); t.paragraph_format.space_after = Pt(2)
sub = doc.add_paragraph(); sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
rs = sub.add_run("ООО «Экоград»  ·  реквизиты и контактные данные"); rs.italic = True
rs.font.size = Pt(11); rs.font.color.rgb = RGBColor(0x5a,0x5a,0x5a)
sub.paragraph_format.space_after = Pt(10)

# структура: ('SEC', 'Заголовок раздела') или (label, value)
ROWS = [
    ("SEC", "Общие сведения"),
    ("Полное наименование", "Общество с ограниченной ответственностью «Экоград»"),
    ("Сокращённое наименование", "ООО «Экоград»"),
    ("Юридический / почтовый адрес", "241004, г. Брянск, проспект Московский, д. 106, офис 513"),
    ("Система налогообложения", "ОСН (плательщик НДС)"),
    ("SEC", "Регистрационные данные"),
    ("ИНН", "3257071351"),
    ("КПП", "325701001"),
    ("ОГРН", "1193256007482"),
    ("SEC", "Банковские реквизиты"),
    ("Банк", "ПАО «БАНК УРАЛСИБ»"),
    ("БИК", "044525787"),
    ("Расчётный счёт", "40702810602350004167"),
    ("Корреспондентский счёт", "30101810100000000787"),
    ("SEC", "Контакты"),
    ("Телефон", "+7 (4832) 37-75-56"),
    ("E-mail", "ecograd32@mail.ru"),
    ("SEC", "Руководство"),
    ("Генеральный директор", "Щемелинин Александр Сергеевич, действует на основании Устава"),
]

tbl = doc.add_table(rows=0, cols=2); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
set_table_borders(tbl, color="D9D9D9")
for a, b in ROWS:
    cells = tbl.add_row().cells
    if a == "SEC":
        c = cells[0].merge(cells[1]); shade(c, "EDEDED"); set_cell_margins(c, 55, 55, 130, 130)
        c.vertical_alignment = VA.CENTER
        pp = c.paragraphs[0]; rr = pp.add_run(b.upper()); rr.bold = True
        rr.font.size = Pt(11); rr.font.color.rgb = RGBColor(0x1B,0x6B,0x3F)
    else:
        cells[0].width = Cm(6); cells[1].width = Cm(11)
        for ci in (0,1):
            set_cell_margins(cells[ci]); cells[ci].vertical_alignment = VA.CENTER
        shade(cells[0], "F5F5F5")
        r0 = cells[0].paragraphs[0].add_run(a); r0.bold = True; r0.font.size = Pt(11)
        r0.font.color.rgb = RGBColor(0x33,0x33,0x33)
        r1 = cells[1].paragraphs[0].add_run(b); r1.font.size = Pt(11)

doc.save(f"{DESK}/Карточка_предприятия_Экоград_бланк.docx")
print("Сохранена карточка")
