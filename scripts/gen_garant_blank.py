# -*- coding: utf-8 -*-
"""Гарантийное письмо ООО «Экоград» → ООО «Агроторг» на фирменном бланке (inline)."""
import os
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

TMP = "/tmp/ecograd_blank"; os.makedirs(TMP, exist_ok=True)
DESK = "/Users/mac/Desktop/eco"
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FR = "/System/Library/Fonts/Supplemental/Arial.ttf"
GREEN = (39,152,88); DGREEN = (20,96,55); GRAY = (90,90,90)
REAL_LOGO = "/Users/mac/Desktop/Логотип Экограда/ecologo.png"

def make_header(path, W=2000, H=470):
    img = Image.new("RGB", (W, H), (255,255,255)); d = ImageDraw.Draw(img)
    logo = Image.open(REAL_LOGO).convert("RGBA")
    lw, lh = logo.size; nh = 380; nw = int(lw*nh/lh)
    logo = logo.resize((nw, nh), Image.LANCZOS); img.paste(logo, (50, 30), logo)
    tx = 50 + nw + 60
    fbig = ImageFont.truetype(FB, 60); fsub = ImageFont.truetype(FR, 42)
    d.text((tx, 90),  "Общество с ограниченной", font=fbig, fill=DGREEN)
    d.text((tx, 162), "ответственностью «Экоград»", font=fbig, fill=DGREEN)
    d.text((tx, 252), "сбор вторсырья:", font=fsub, fill=GRAY)
    d.text((tx, 304), "макулатура · полиэтилен", font=fsub, fill=GRAY)
    d.rectangle([50, H-58, W-50, H-44], fill=GREEN)
    d.rectangle([50, H-38, W-50, H-32], fill=DGREEN)
    img.save(path)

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

# ================= DOCX (всё в теле) =================
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.paragraph_format.space_after = Pt(4); st.paragraph_format.line_spacing = 1.05
sec = doc.sections[0]
sec.top_margin = Cm(1.0); sec.bottom_margin = Cm(1.2)
sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.0)

# шапка-логотип
lg = doc.add_paragraph(); lg.alignment = WD_ALIGN_PARAGRAPH.CENTER
lg.paragraph_format.space_after = Pt(4)
lg.add_run().add_picture(head_p, width=Cm(17))
# реквизиты сверху
rq = doc.add_paragraph(); rq.alignment = WD_ALIGN_PARAGRAPH.CENTER
rq.paragraph_format.space_after = Pt(14)
rq.add_run().add_picture(strip_p, width=Cm(17))

def p(text="", bold=False, align="just", size=12, sa=4):
    par = doc.add_paragraph()
    par.alignment = {"just":WD_ALIGN_PARAGRAPH.JUSTIFY, "center":WD_ALIGN_PARAGRAPH.CENTER,
                     "right":WD_ALIGN_PARAGRAPH.RIGHT, "left":WD_ALIGN_PARAGRAPH.LEFT}[align]
    par.paragraph_format.space_after = Pt(sa)
    r = par.add_run(text); r.bold = bold; r.font.size = Pt(size); return par

p("Исх. № ________ от «____» __________ 2026 г.", align="left", sa=8)
ad = doc.add_paragraph(); ad.alignment = WD_ALIGN_PARAGRAPH.RIGHT
ad.paragraph_format.space_after = Pt(12)
ad.add_run("Генеральному директору\nООО «Агроторг»\n____________________________")
p("ГАРАНТИЙНОЕ ПИСЬМО", bold=True, align="center", size=14, sa=12)

p("Настоящим письмом Общество с ограниченной ответственностью «Экоград» "
  "(ИНН 3257071351, ОГРН 1193256007482) в лице генерального директора "
  "Щемелинина Александра Сергеевича, действующего на основании Устава, "
  "гарантирует оплату задолженности перед ООО «Агроторг» по договору "
  "№ 8040291201-178826245 (6-2-060/017884-24) в размере "
  "______________ (__________________________________) рублей ____ копеек, "
  "в том числе НДС, в срок до «____» __________ 2026 года.", sa=8)
p("Обязательства по оплате будут исполнены путём перечисления денежных средств "
  "на расчётный счёт ООО «Агроторг», указанный в договоре, в полном объёме "
  "в установленный настоящим письмом срок.", sa=8)
p("В случае нарушения указанного срока ООО «Экоград» обязуется уплатить "
  "задолженность с учётом неустойки (пени), предусмотренной условиями договора "
  "№ 8040291201-178826245 (6-2-060/017884-24).", sa=8)
p("Платёжеспособность и исполнение обязательств гарантируем.", sa=24)

s1 = doc.add_paragraph()
s1.add_run("Генеральный директор\nООО «Экоград»            _________________ / А. С. Щемелинин /")
s2 = doc.add_paragraph(); s2.paragraph_format.space_before = Pt(6)
s2.add_run("М.П.")

out = f"{DESK}/Гарантийное_письмо_Агроторг_бланк.docx"
doc.save(out)
print("Сохранено:", out)
