# -*- coding: utf-8 -*-
"""Гарантийное письмо ООО «Экоград» → ООО «Агроторг» об оплате по договору."""
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)

def p(text="", bold=False, align="just", size=12, italic=False):
    par = doc.add_paragraph()
    par.alignment = {"just":WD_ALIGN_PARAGRAPH.JUSTIFY, "center":WD_ALIGN_PARAGRAPH.CENTER,
                     "right":WD_ALIGN_PARAGRAPH.RIGHT, "left":WD_ALIGN_PARAGRAPH.LEFT}[align]
    r = par.add_run(text); r.bold = bold; r.italic = italic; r.font.size = Pt(size)
    return par

# ---------- ШАПКА (реквизиты Экограда) ----------
hp = doc.add_paragraph(); hp.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = hp.add_run("ООО «ЭКОГРАД»"); r.bold = True; r.font.size = Pt(14)
p("241004, г. Брянск, проспект Московский, д. 106, офис 513", size=10, align="left")
p("ИНН 3257071351 / КПП 325701001 · ОГРН 1193256007482", size=10, align="left")
p("р/с 40702810602350004167 в ПАО «БАНК УРАЛСИБ», БИК 044525787, к/с 30101810100000000787", size=10, align="left")
p("тел.: ________________ · e-mail: ecograd32@mail.ru", size=10, align="left")
doc.add_paragraph("─" * 70)

# исходящий номер + адресат
p("Исх. № ________ от «____» __________ 2026 г.", align="left")
doc.add_paragraph("")
ad = doc.add_paragraph(); ad.alignment = WD_ALIGN_PARAGRAPH.RIGHT
ad.add_run("Генеральному директору\nООО «Агроторг»\n____________________________")
doc.add_paragraph("")

# заголовок
p("ГАРАНТИЙНОЕ ПИСЬМО", bold=True, align="center", size=14)
doc.add_paragraph("")

# тело
p(
    "Настоящим письмом Общество с ограниченной ответственностью «Экоград» "
    "(ИНН 3257071351, ОГРН 1193256007482) в лице генерального директора "
    "Щемелинина Александра Сергеевича, действующего на основании Устава, "
    "гарантирует оплату задолженности перед ООО «Агроторг» по договору "
    "№ 8040291201-178826245 (6-2-060/017884-24) в размере "
    "______________ (__________________________________) рублей ____ копеек, "
    "в том числе НДС, в срок до «____» __________ 2026 года."
)
p(
    "Обязательства по оплате будут исполнены путём перечисления денежных средств "
    "на расчётный счёт ООО «Агроторг», указанный в договоре, в полном объёме "
    "в установленный настоящим письмом срок."
)
p(
    "В случае нарушения указанного срока ООО «Экоград» обязуется уплатить "
    "задолженность с учётом неустойки (пени), предусмотренной условиями договора "
    "№ 8040291201-178826245 (6-2-060/017884-24)."
)
p("Гарантию подтверждаем. Платёжеспособность гарантируем.")
doc.add_paragraph("")

# подпись
p("Генеральный директор", align="left")
p("ООО «Экоград»                          _________________ / А. С. Щемелинин /", align="left")
doc.add_paragraph("")
p("М.П.", align="left")

out = "/Users/mac/Desktop/eco/Гарантийное_письмо_Агроторг_Экоград.docx"
doc.save(out)
print("Сохранено:", out)
