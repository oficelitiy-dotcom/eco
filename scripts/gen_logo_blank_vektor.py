# -*- coding: utf-8 -*-
"""Логотип ООО «Вектор» (самосвалы) + фирменный бланк.

Айдентика единая с карточкой (scripts/gen_card_vektor.py): гексагон-самосвал,
синяя гамма (navy/blue), тёплый золотой акцент, вордмарк «ВЕКТОР» (Arial, разрядка).

На выходе:
  Логотип_Вектор/Логотип_горизонтальный.png   — основной лок-ап (эмблема + вордмарк)
  Логотип_Вектор/Логотип_вертикальный.png     — стековый лок-ап
  Логотип_Вектор/Логотип_на_тёмном.png         — инверсия на navy (для печатей/тёмного)
  Логотип_Вектор/Эмблема.png                    — только знак
  Фирменный_бланк_Вектор.docx                   — бланк (шапка-логотип + реквизиты-футер)
"""
import os, math
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

DESK = "/Users/mac/Desktop/eco"
BRAND = f"{DESK}/Фирменный стиль Вектор"; os.makedirs(BRAND, exist_ok=True)
LOGODIR = f"{BRAND}/Логотип"; os.makedirs(LOGODIR, exist_ok=True)
TMP = "/tmp/vektor_brand"; os.makedirs(TMP, exist_ok=True)
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FR = "/System/Library/Fonts/Supplemental/Arial.ttf"

# ---------- палитра ----------
NAVY  = (0x17, 0x32, 0x4F); BLUE = (0x2E, 0x6F, 0xB5)
STEEL = (0xC3, 0xD3, 0xE4); GOLD = (0xC8, 0x92, 0x2B); GRAY = (0x5a, 0x5a, 0x5a)

# =======================================================================
#  ЭМБЛЕМА: гексагон-бейдж с самосвалом (поднятый кузов), суперсэмплинг ×4
#  (та же геометрия, что в карточке)
# =======================================================================
def make_emblem(path, S=600, frame=True, light_on_dark=False, shape='hex'):
    if shape == 'badge':
        light_on_dark = True          # светлый самосвал на тёмном бейдже
    steel = (255, 255, 255) if light_on_dark else STEEL
    navy  = STEEL if light_on_dark else NAVY
    blue  = (0x7F, 0xB0, 0xE6) if light_on_dark else BLUE
    gold  = GOLD
    NAVY4 = navy + (255,); BLUE4 = blue + (255,); STEEL4 = steel + (255,); GOLD4 = gold + (255,)
    N = 1120                     # КАЛИБРОВАННЫЙ холст (геометрия завязана на него) → ресайз в конце
    CX = CY = N / 2.0
    R = 470
    PX, PY = 538, 540
    SC = 1.05; DX, DY = 22, 20
    def T(p): return (PX + (p[0]-PX)*SC + DX, PY + (p[1]-PY)*SC + DY)
    def TL(pts): return [T(p) for p in pts]
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    if shape == 'badge':
        cr = 508                       # залитый круглый бейдж + золотое кольцо
        d.ellipse([CX-cr, CY-cr, CX+cr, CY+cr], fill=NAVY + (255,))
        d.ellipse([CX-cr, CY-cr, CX+cr, CY+cr], outline=GOLD + (255,), width=24)
    elif frame:
        hexv = [(CX + R*math.cos(math.radians(a)), CY + R*math.sin(math.radians(a)))
                for a in (0, 60, 120, 180, 240, 300)]
        d.line(hexv + [hexv[0]], fill=STEEL4, width=18, joint="curve")
    gb = TL([(262, 768), (812, 796)]); d.rounded_rectangle([gb[0][0], gb[0][1], gb[1][0], gb[1][1]], radius=15, fill=GOLD4)
    ch = TL([(244, 600), (836, 632)]); d.rounded_rectangle([ch[0][0], ch[0][1], ch[1][0], ch[1][1]], radius=15, fill=NAVY4)
    bed = TL([(250, 470), (668, 285), (642, 452), (258, 560)]); d.polygon(bed, fill=BLUE4); d.line(bed + [bed[0]], fill=NAVY4, width=12, joint="curve")
    rim = TL([(268, 460), (654, 300)]); d.line([rim[0], rim[1]], fill=NAVY4, width=8)
    tgl = TL([(252, 472), (262, 558)]); d.line([tgl[0], tgl[1]], fill=STEEL4, width=7)
    r0 = T((470, 616)); r1 = T((558, 498)); d.line([r0, r1], fill=NAVY4, width=13)
    for c in (r0, r1): d.ellipse([c[0]-8, c[1]-8, c[0]+8, c[1]+8], fill=NAVY4)
    pv = T((272, 574)); d.ellipse([pv[0]-14, pv[1]-14, pv[0]+14, pv[1]+14], fill=NAVY4)
    for wx, wy in [(355, 680), (700, 680)]:
        c = T((wx, wy))
        for rad, col in ((82, NAVY4), (45, STEEL4), (17, NAVY4)):
            d.ellipse([c[0]-rad, c[1]-rad, c[0]+rad, c[1]+rad], fill=col)
    cab = TL([(672, 425), (772, 425), (808, 510), (826, 510), (826, 600), (672, 600)]); d.polygon(cab, fill=NAVY4)
    win = TL([(690, 448), (760, 448), (792, 504), (690, 504)]); d.polygon(win, fill=STEEL4)
    out = img.resize((S, S), Image.LANCZOS)
    if path: out.save(path)
    return out

# =======================================================================
#  ТЕКСТ С РАЗРЯДКОЙ
# =======================================================================
def tracked_w(font, text, trk):
    return sum(font.getlength(c) for c in text) + trk * (len(text) - 1)

def draw_tracked(d, xy, text, font, fill, trk):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + trk
    return x - trk

def autocrop(img, pad):
    bb = img.getbbox()
    if not bb: return img
    x0, y0, x1, y1 = bb
    out = Image.new("RGBA", (x1 - x0 + 2*pad, y1 - y0 + 2*pad), (0, 0, 0, 0))
    out.paste(img.crop((x0, y0, x1, y1)), (pad, pad))
    return out

# =======================================================================
#  ЛОГОТИП — ГОРИЗОНТАЛЬНЫЙ ЛОК-АП
# =======================================================================
def logo_horizontal(path, on_dark=False, shape='hex'):
    emb_s = 560
    emb = make_emblem(None, S=emb_s, light_on_dark=on_dark, shape=shape)
    fw = ImageFont.truetype(FB, 236)            # ВЕКТОР
    fs = ImageFont.truetype(FR, 50)             # дескриптор
    word = "ВЕКТОР"; trk_w = 26
    desc = "самосвалы  ·  грузоперевозки нерудных материалов"; trk_s = 2
    navy = STEEL if on_dark else NAVY
    gray = (0xB8, 0xC6, 0xD8) if on_dark else GRAY
    ww = tracked_w(fw, word, trk_w)
    sw = tracked_w(fs, desc, trk_s)
    text_w = max(ww, sw)
    aw, dw = fw.getmetrics(); word_h = aw + dw
    asc, dsc = fs.getmetrics(); desc_h = asc + dsc
    rule_gap = 26; rule_h = 9; sub_gap = 22
    block_h = word_h + rule_gap + rule_h + sub_gap + desc_h
    pad = 70; gap = 80
    W = pad + emb_s + gap + int(text_w) + pad
    H = pad*2 + emb_s
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    img.paste(emb, (pad, (H - emb_s)//2), emb)
    tx = pad + emb_s + gap
    ty = (H - block_h)//2
    draw_tracked(d, (tx, ty), word, fw, navy, trk_w)
    ry = ty + word_h + rule_gap
    d.rounded_rectangle([tx, ry, tx + int(text_w), ry + rule_h], radius=rule_h//2, fill=GOLD)
    draw_tracked(d, (tx, ry + rule_h + sub_gap), desc, fs, gray, trk_s)
    img = autocrop(img, 40)
    if on_dark:
        bg = Image.new("RGBA", img.size, NAVY + (255,)); bg.alpha_composite(img); img = bg
    img.save(path)

# =======================================================================
#  ЛОГОТИП — ВЕРТИКАЛЬНЫЙ (СТЕКОВЫЙ) ЛОК-АП
# =======================================================================
def logo_stacked(path):
    emb_s = 560
    emb = make_emblem(None, S=emb_s)
    fw = ImageFont.truetype(FB, 210)
    fs = ImageFont.truetype(FR, 44)
    word = "ВЕКТОР"; trk_w = 40
    desc = "САМОСВАЛЫ · ГРУЗОПЕРЕВОЗКИ"; trk_s = 8
    ww = tracked_w(fw, word, trk_w); sw = tracked_w(fs, desc, trk_s)
    aw, dw = fw.getmetrics(); asc, dsc = fs.getmetrics()
    W = int(max(emb_s, ww, sw)) + 160
    H = emb_s + 40 + (aw+dw) + 26 + 9 + 22 + (asc+dsc) + 120
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    img.paste(emb, ((W - emb_s)//2, 40), emb)
    ty = 40 + emb_s + 40
    draw_tracked(d, ((W - ww)//2, ty), word, fw, NAVY, trk_w)
    ry = ty + (aw+dw) + 26
    rw = int(max(ww*0.62, 220))
    d.rounded_rectangle([(W-rw)//2, ry, (W+rw)//2, ry+9], radius=4, fill=GOLD)
    draw_tracked(d, ((W - sw)//2, ry + 9 + 22), desc, fs, BLUE, trk_s)
    img = autocrop(img, 50)
    img.save(path)

# =======================================================================
#  ШАПКА-БАННЕР для бланка (эмблема + вордмарк + акцент-полосы + контакты)
# =======================================================================
TINT = (0xEA, 0xF0, 0xF6)   # светло-голубой (как секции карточки)
RULE = (0xD6, 0xE0, 0xEC)

FI = "/System/Library/Fonts/Supplemental/Arial Italic.ttf"

def letterhead_header(path, W=2480, shape='hex'):
    """Шапка КАК В КАРТОЧКЕ: крупная эмблема по центру + большой «ВЕКТОР» + слоган."""
    strip_h = 116
    emb_s = 520
    fw = ImageFont.truetype(FB, 196)     # ВЕКТОР (крупно, как в карточке)
    fn = ImageFont.truetype(FI, 60)      # полное наименование (курсив)
    ftag = ImageFont.truetype(FB, 56)    # слоган
    fm = ImageFont.truetype(FB, 35)      # лента-реквизиты
    word = "ВЕКТОР"; trk_w = 26
    name = "Общество с ограниченной ответственностью «Вектор»"
    tag = "ГРУЗ  В  ВЕРНОМ  НАПРАВЛЕНИИ"; trk_t = 14
    word_h = sum(fw.getmetrics()); name_h = sum(fn.getmetrics()); tag_h = sum(ftag.getmetrics())
    pad_top = 30; g1 = 12; g2 = 14; g3 = 18; tail = 30
    H = pad_top + emb_s + g1 + word_h + g2 + name_h + g3 + tag_h + tail
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255)); d = ImageDraw.Draw(img)
    emb = make_emblem(None, S=emb_s, shape=shape)
    img.paste(emb, ((W - emb_s)//2, pad_top), emb)
    y = pad_top + emb_s + g1
    ww = tracked_w(fw, word, trk_w); draw_tracked(d, ((W - ww)//2, y), word, fw, NAVY, trk_w); y += word_h + g2
    nw = fn.getlength(name); d.text(((W - nw)//2, y), name, font=fn, fill=(0x5a, 0x5a, 0x5a)); y += name_h + g3
    tw = tracked_w(ftag, tag, trk_t); draw_tracked(d, ((W - tw)//2, y), tag, ftag, BLUE, trk_t)
    img.save(path)

# =======================================================================
#  ФУТЕР-ПОЛОСА реквизитов для бланка
# =======================================================================
def letterhead_footer(path, W=2480, H=252):
    """Насыщенный синий подвал: реквизиты белым, золотой кант сверху."""
    img = Image.new("RGBA", (W, H), BLUE + (255,)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 9], fill=GOLD)
    fh = ImageFont.truetype(FB, 36); f = ImageFont.truetype(FR, 32)
    t = "ООО «ВЕКТОР»"
    draw_tracked(d, ((W - tracked_w(fh, t, 8))//2, 40), t, fh, (255, 255, 255), 8)
    LT = (0xE6, 0xEF, 0xFA)
    lines = [
        "ИНН 3200013450   ·   КПП 320001001   ·   ОГРН 1253200004144",
        "Банк ВТБ (ПАО)   ·   р/с 40702810900810091415   ·   к/с 30101810145250000411   ·   БИК 044525411",
        "241050, г. Брянск, ул. Урицкого, д. 9а, помещение 43   ·   vektorbryansk2025@yandex.ru",
    ]
    y = 100
    for ln in lines:
        d.text(((W - f.getlength(ln))//2, y), ln, font=f, fill=LT); y += 40
    img.save(path)

def make_watermark(path, S=1000, opacity=0.10):
    """Бледная эмблема-водяной знак (заполняет центр листа, не мешая тексту)."""
    emb = make_emblem(None, S=S)
    r, g, b, a = emb.split()
    a = a.point(lambda v: int(v * opacity))
    emb.putalpha(a)
    emb.save(path)

# ---------- генерация растров ----------
P_EMB   = f"{LOGODIR}/Эмблема.png"
P_HOR   = f"{LOGODIR}/Логотип_горизонтальный.png"
P_VER   = f"{LOGODIR}/Логотип_вертикальный.png"
P_DARK  = f"{LOGODIR}/Логотип_на_тёмном.png"
make_emblem(P_EMB, S=800)
logo_horizontal(P_HOR)
logo_stacked(P_VER)
logo_horizontal(P_DARK, on_dark=True)
# --- ВАРИАНТ 2: круглый бейдж-эмблема ---
P_EMB2 = f"{LOGODIR}/Эмблема_вариант2_бейдж.png"
P_HOR2 = f"{LOGODIR}/Логотип_горизонтальный_вариант2.png"
make_emblem(P_EMB2, S=800, shape='badge')
logo_horizontal(P_HOR2, shape='badge')

HEAD  = f"{TMP}/head.png";  FOOT = f"{TMP}/foot.png"; WM = f"{TMP}/watermark.png"
HEAD2 = f"{TMP}/head2.png"
letterhead_header(HEAD); letterhead_header(HEAD2, shape='badge')
letterhead_footer(FOOT); make_watermark(WM)
print("Логотипы:", LOGODIR)

# =======================================================================
#  ФИРМЕННЫЙ БЛАНК (docx) — всё в теле документа; два варианта логотипа
# =======================================================================
PAGE_W = 21.0  # А4

def set_page_watermark(par, img_path, width_cm):
    """Плавающая эмблема по центру листа, за текстом (водяной знак)."""
    run = par.add_run()
    run.add_picture(img_path, width=Cm(width_cm))
    drawing = run._r.find(qn('w:drawing'))
    inline = drawing[0]
    cx = inline.find(qn('wp:extent')).get('cx'); cy = inline.find(qn('wp:extent')).get('cy')
    docPr = inline.find(qn('wp:docPr')); graphic = inline.find(qn('a:graphic'))
    anchor = OxmlElement('wp:anchor')
    for k, v in [('behindDoc', '1'), ('distT', '0'), ('distB', '0'), ('distL', '0'), ('distR', '0'),
                 ('simplePos', '0'), ('locked', '0'), ('layoutInCell', '1'),
                 ('allowOverlap', '1'), ('relativeHeight', '0')]:
        anchor.set(k, v)
    sp = OxmlElement('wp:simplePos'); sp.set('x', '0'); sp.set('y', '0'); anchor.append(sp)
    for tag, rel in (('wp:positionH', 'page'), ('wp:positionV', 'page')):
        pos = OxmlElement(tag); pos.set('relativeFrom', rel)
        al = OxmlElement('wp:align'); al.text = 'center'; pos.append(al); anchor.append(pos)
    ext = OxmlElement('wp:extent'); ext.set('cx', cx); ext.set('cy', cy); anchor.append(ext)
    ee = OxmlElement('wp:effectExtent')
    for e in ('l', 't', 'r', 'b'): ee.set(e, '0')
    anchor.append(ee); anchor.append(OxmlElement('wp:wrapNone'))
    anchor.append(docPr); anchor.append(OxmlElement('wp:cNvGraphicFramePr')); anchor.append(graphic)
    drawing.remove(inline); drawing.append(anchor)

def build_blank(head_path, out_path):
    """Собрать фирменный бланк. ВСЁ В ТЕЛЕ ДОКУМЕНТА — чтобы в Word показывалось
       в ПОЛНУЮ СИЛУ (колонтитулы Word рисует бледно-серыми)."""
    doc = Document()
    st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
    st.paragraph_format.line_spacing = 1.15
    sec = doc.sections[0]
    sec.page_width = Cm(PAGE_W); sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.4); sec.bottom_margin = Cm(1.4)
    sec.left_margin = Cm(2.0); sec.right_margin = Cm(2.0)
    IMG_W = 17.0

    # шапка-логотип (как в карточке)
    hp = doc.add_paragraph(); hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.paragraph_format.space_after = Pt(6)
    hp.add_run().add_picture(head_path, width=Cm(IMG_W))
    try:
        set_page_watermark(hp, WM, width_cm=10.5)
    except Exception as e:
        print("watermark warn:", e)

    # реквизиты вверху (сразу под логотипом)
    rq = doc.add_paragraph(); rq.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rq.paragraph_format.space_after = Pt(12)
    rq.add_run().add_picture(FOOT, width=Cm(IMG_W))

    # дата / №
    top = doc.add_paragraph(); top.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rt = top.add_run("«____» __________ 20__ г.        № _______")
    rt.font.size = Pt(11); rt.font.color.rgb = RGBColor(0x2E, 0x6F, 0xB5)

    doc.add_paragraph("")
    ph = doc.add_paragraph(); ph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rr = ph.add_run("[ место для текста документа ]"); rr.italic = True
    rr.font.color.rgb = RGBColor(0xA9, 0xB4, 0xC2)

    for _ in range(12):
        doc.add_paragraph("")

    # подпись (без линеек/рамок)
    s1 = doc.add_paragraph()
    r1 = s1.add_run("Генеральный директор  ООО «Вектор»")
    r1.bold = True; r1.font.color.rgb = RGBColor(0x17, 0x32, 0x4F)
    s1.add_run("\n\n_________________  /  О. В. Филонова  /")
    s2 = doc.add_paragraph(); s2.paragraph_format.space_before = Pt(10)
    rmp = s2.add_run("М.П."); rmp.bold = True; rmp.font.color.rgb = RGBColor(0x17, 0x32, 0x4F)

    doc.save(out_path)
    print("Бланк:", out_path)

build_blank(HEAD,  f"{BRAND}/Фирменный_бланк_Вектор.docx")
build_blank(HEAD2, f"{BRAND}/Фирменный_бланк_Вектор_вариант2.docx")
