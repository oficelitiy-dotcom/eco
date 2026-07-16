# -*- coding: utf-8 -*-
"""Красивая «Карточка предприятия» для ООО «Вектор» (в стиле карточки СРС32)."""
import os
from PIL import Image, ImageDraw
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

DESK = "/Users/mac/Desktop/eco"
BRAND = f"{DESK}/Фирменный стиль Вектор"; os.makedirs(BRAND, exist_ok=True)
TMP = "/tmp/vektor_card"; os.makedirs(TMP, exist_ok=True)

# ---------- ПАЛИТРА (синяя гамма + мягкий акцент) ----------
NAVY   = (0x17, 0x32, 0x4F)   # тёмно-синий — заголовки
BLUE   = (0x2E, 0x6F, 0xB5)   # основной синий — акцент
STEEL  = (0xC3, 0xD3, 0xE4)   # бледный стально-синий — контур эмблемы
GOLD   = (0xC8, 0x92, 0x2B)   # тёплый акцент (перекличка с карточкой СРС32)

# =======================================================================
#  ЭМБЛЕМА: гексагон-бейдж с самосвалом (поднятый кузов) — суперсэмплинг ×4
#  Family-стиль с карточкой СРС32 (гексагон) + тёплый золотой акцент.
# =======================================================================
import math

def make_emblem(path, S=280):
    NAVY4 = NAVY + (255,); BLUE4 = BLUE + (255,); STEEL4 = STEEL + (255,); GOLD4 = GOLD + (255,)
    SS = 4; N = S * SS
    CX = CY = N / 2.0
    R = 470                      # радиус описанной окружности гексагона (flat-top)
    PX, PY = 538, 540            # визуальный центр самосвала (в локальных координатах)
    SC = 1.05; DX, DY = 22, 20   # масштаб/сдвиг на центр бейджа

    def T(p):
        return (PX + (p[0]-PX)*SC + DX, PY + (p[1]-PY)*SC + DY)
    def TL(pts): return [T(p) for p in pts]

    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # 1) гексагон-рамка (тонкая, бледно-стальная, скруглённые углы)
    hexv = [(CX + R*math.cos(math.radians(a)), CY + R*math.sin(math.radians(a)))
            for a in (0, 60, 120, 180, 240, 300)]
    d.line(hexv + [hexv[0]], fill=STEEL4, width=18, joint="curve")

    # 2) золотой акцент — «дорога» под самосвалом
    gb = TL([(262, 768), (812, 796)])
    d.rounded_rectangle([gb[0][0], gb[0][1], gb[1][0], gb[1][1]], radius=15, fill=GOLD4)

    # 3) рама / шасси (navy)
    ch = TL([(244, 600), (836, 632)])
    d.rounded_rectangle([ch[0][0], ch[0][1], ch[1][0], ch[1][1]], radius=15, fill=NAVY4)

    # 4) поднятый кузов-самосвал (синяя трапеция, наклон к кабине = разгрузка)
    bed = TL([(250, 470), (668, 285), (642, 452), (258, 560)])
    d.polygon(bed, fill=BLUE4)
    d.line(bed + [bed[0]], fill=NAVY4, width=12, joint="curve")
    rim = TL([(268, 460), (654, 300)]); d.line([rim[0], rim[1]], fill=NAVY4, width=8)
    tg = TL([(252, 472), (262, 558)]); d.line([tg[0], tg[1]], fill=STEEL4, width=7)

    # гидроцилиндр подъёма (сигнал самосвального механизма)
    r0 = T((470, 616)); r1 = T((558, 498))
    d.line([r0, r1], fill=NAVY4, width=13)
    for c in (r0, r1): d.ellipse([c[0]-8, c[1]-8, c[0]+8, c[1]+8], fill=NAVY4)
    pv = T((272, 574)); d.ellipse([pv[0]-14, pv[1]-14, pv[0]+14, pv[1]+14], fill=NAVY4)

    # 5) колёса (navy шина + стальной диск + navy ступица)
    for wx, wy in [(355, 680), (700, 680)]:
        c = T((wx, wy))
        for rad, col in ((82, NAVY4), (45, STEEL4), (17, NAVY4)):
            d.ellipse([c[0]-rad, c[1]-rad, c[0]+rad, c[1]+rad], fill=col)

    # 6) кабина (navy) спереди
    cab = TL([(672, 425), (772, 425), (808, 510), (826, 510), (826, 600), (672, 600)])
    d.polygon(cab, fill=NAVY4)
    # 7) стекло кабины (стальное)
    win = TL([(690, 448), (760, 448), (792, 504), (690, 504)])
    d.polygon(win, fill=STEEL4)

    img.resize((S, S), Image.LANCZOS).save(path)

EMB = f"{TMP}/emblem.png"; make_emblem(EMB)

# =======================================================================
#  ХЕЛПЕРЫ ДЛЯ WORD
# =======================================================================
def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear'); shd.set(qn('w:fill'), color)
    tcPr.append(shd)

def set_table_borders(table, color="D6E0EC", sz=8):
    tblPr = table._tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), str(sz))
        e.set(qn('w:space'), '0'); e.set(qn('w:color'), color)
        b.append(e)
    tblPr.append(b)

def set_cell_margins(cell, t=60, b=60, l=140, r=140):
    tcPr = cell._tc.get_or_add_tcPr(); m = OxmlElement('w:tcMar')
    for tag, val in (('top', t), ('bottom', b), ('left', l), ('right', r)):
        n = OxmlElement(f'w:{tag}'); n.set(qn('w:w'), str(val)); n.set(qn('w:type'), 'dxa'); m.append(n)
    tcPr.append(m)

def spacing(run, val):
    """Разрядка (character spacing) в двадцатых пункта."""
    rPr = run._element.get_or_add_rPr()
    s = OxmlElement('w:spacing'); s.set(qn('w:val'), str(val)); rPr.append(s)

def bottom_rule(par, color, sz=12):
    """Тонкая цветная линейка под абзацем."""
    pPr = par._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr')
    bt = OxmlElement('w:bottom')
    bt.set(qn('w:val'), 'single'); bt.set(qn('w:sz'), str(sz))
    bt.set(qn('w:space'), '6'); bt.set(qn('w:color'), color)
    pbdr.append(bt); pPr.append(pbdr)

def rgb(t): return RGBColor(*t)

def set_row_height(row, cm, exact=False):
    """Минимальная (или точная) высота строки, чтобы заполнить лист."""
    if cm <= 0:
        return
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement('w:trHeight'); h.set(qn('w:val'), str(int(cm * 567)))
    h.set(qn('w:hRule'), 'exact' if exact else 'atLeast'); trPr.append(h)

# =======================================================================
#  ДОКУМЕНТ
# =======================================================================
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.paragraph_format.space_after = Pt(0); st.paragraph_format.line_spacing = 1.0
sec = doc.sections[0]
sec.top_margin = Cm(1.0); sec.bottom_margin = Cm(0.8)
sec.left_margin = Cm(1.8); sec.right_margin = Cm(1.8)

# ============ РАЗМЕРЫ: заполнить весь лист А4, но строго ОДНА страница ============
EMB_CM   = 3.8
WORD_PT  = 40;   WORD_SP = 140
NAME_PT  = 13
SLOG_PT  = 11.5; SLOG_SP = 70
META_PT  = 9.5;  META_SP = 33
SEC_PT   = 12;   SEC_SP  = 42; SEC_PAD_TB = 82
LBL_PT   = 11.5
VAL_PT   = 12.5
CELL_TB  = 82;   CELL_LR = 175
LBL_CM   = 5.6;  VAL_CM  = 11.6
DATA_ROW_MIN = 0.0    # мягкий пол высоты строки данных (0 = выкл, естественная высота)
SEC_ROW_MIN  = 0.0    # мягкий пол высоты строки-раздела

# --- эмблема ---
lg = doc.add_paragraph(); lg.alignment = WD_ALIGN_PARAGRAPH.CENTER
lg.paragraph_format.space_after = Pt(4)
lg.add_run().add_picture(EMB, width=Cm(EMB_CM))

# --- вордмарк ВЕКТОР ---
wm = doc.add_paragraph(); wm.alignment = WD_ALIGN_PARAGRAPH.CENTER
wm.paragraph_format.space_after = Pt(0)
rw = wm.add_run("ВЕКТОР"); rw.bold = True; rw.font.name = "Arial"
rw.font.size = Pt(WORD_PT); rw.font.color.rgb = rgb(NAVY); spacing(rw, WORD_SP)

# --- полное наименование ---
fn = doc.add_paragraph(); fn.alignment = WD_ALIGN_PARAGRAPH.CENTER
fn.paragraph_format.space_after = Pt(7)
rf = fn.add_run("Общество с ограниченной ответственностью «Вектор»")
rf.italic = True; rf.font.size = Pt(NAME_PT); rf.font.color.rgb = rgb((0x5a, 0x5a, 0x5a))

# --- слоган ---
tg = doc.add_paragraph(); tg.alignment = WD_ALIGN_PARAGRAPH.CENTER
tg.paragraph_format.space_after = Pt(9)
rt = tg.add_run("ГРУЗ  В  ВЕРНОМ  НАПРАВЛЕНИИ"); rt.bold = True; rt.font.name = "Arial"
rt.font.size = Pt(SLOG_PT); rt.font.color.rgb = rgb(BLUE); spacing(rt, SLOG_SP)

# --- строка-метаданные с линейкой ---
ms = doc.add_paragraph(); ms.alignment = WD_ALIGN_PARAGRAPH.CENTER
ms.paragraph_format.space_after = Pt(13)
rm = ms.add_run("ООО «ВЕКТОР»   ·   г. БРЯНСК   ·   ОСН   ·   САМОСВАЛЫ   ·   ОГРН 1253200004144")
rm.font.name = "Arial"; rm.font.size = Pt(META_PT); rm.font.color.rgb = rgb(NAVY); spacing(rm, META_SP)
bottom_rule(ms, "D6E0EC", sz=10)

# --- структура таблицы ---
ROWS = [
    ("SEC", "[01]  Реквизиты"),
    ("Полное наименование", "Общество с ограниченной ответственностью «Вектор»"),
    ("Сокращённое наименование", "ООО «Вектор»"),
    ("Вид деятельности", "Грузоперевозки самосвалами · услуги самосвальной техники (перевозка нерудных материалов: песок, щебень, грунт)"),
    ("Юридический / почтовый адрес", "241050, г. Брянск, ул. Урицкого, д. 9а, помещение 43"),
    ("Система налогообложения", "ОСН (общая, плательщик НДС)"),
    ("ИНН", "3200013450"),
    ("КПП", "320001001"),
    ("ОГРН", "1253200004144"),
    ("Генеральный директор", "Филонова Ольга Викторовна, действует на основании Устава"),
    ("SEC", "[02]  Банковские реквизиты"),
    ("Банк", "Банк ВТБ (ПАО)"),
    ("БИК", "044525411"),
    ("Расчётный счёт", "40702810900810091415"),
    ("Корреспондентский счёт", "30101810145250000411"),
    ("SEC", "Контакты"),
    ("E-mail", "vektorbryansk2025@yandex.ru"),
]

tbl = doc.add_table(rows=0, cols=2); tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
set_table_borders(tbl, color="D6E0EC")
for a, b in ROWS:
    row = tbl.add_row(); cells = row.cells
    if a == "SEC":
        c = cells[0].merge(cells[1]); shade(c, "EAF0F6"); set_cell_margins(c, SEC_PAD_TB, SEC_PAD_TB, 150, 150)
        c.vertical_alignment = VA.CENTER
        pp = c.paragraphs[0]; rr = pp.add_run(b.upper()); rr.bold = True; rr.font.name = "Arial"
        rr.font.size = Pt(SEC_PT); rr.font.color.rgb = rgb(NAVY); spacing(rr, SEC_SP)
        set_row_height(row, SEC_ROW_MIN)
    else:
        cells[0].width = Cm(LBL_CM); cells[1].width = Cm(VAL_CM)
        for ci in (0, 1):
            set_cell_margins(cells[ci], CELL_TB, CELL_TB, CELL_LR, CELL_LR)
            cells[ci].vertical_alignment = VA.CENTER
        shade(cells[0], "F5F7FA")
        r0 = cells[0].paragraphs[0].add_run(a); r0.bold = True; r0.font.name = "Arial"
        r0.font.size = Pt(LBL_PT); r0.font.color.rgb = rgb((0x33, 0x3B, 0x45))
        r1 = cells[1].paragraphs[0].add_run(b); r1.font.size = Pt(VAL_PT)
        r1.font.color.rgb = rgb((0x22, 0x22, 0x22))
        set_row_height(row, DATA_ROW_MIN)

# --- подпись-футер ---
ft = doc.add_paragraph(); ft.alignment = WD_ALIGN_PARAGRAPH.CENTER
ft.paragraph_format.space_before = Pt(10)
rft = ft.add_run("Реквизиты предоставлены для заключения договоров и оформления расчётов")
rft.italic = True; rft.font.size = Pt(9.5); rft.font.color.rgb = rgb((0x8a, 0x8a, 0x8a))

out = f"{BRAND}/Карточка_предприятия_Вектор.docx"
doc.save(out)
print("Сохранено:", out)
