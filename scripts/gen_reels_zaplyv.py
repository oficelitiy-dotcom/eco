# -*- coding: utf-8 -*-
"""Прикольный вертикальный реелс «ЗАПЛЫВ» из мем-карточек. MP4 1080x1920."""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
import imageio.v2 as imageio

OUT = "/Users/mac/Desktop/eco/reels_video"; os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 25
AB  = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
ABL = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
EMOJI = "/System/Library/Fonts/Apple Color Emoji.ttc"
WHITE=(255,255,255); YEL=(255,225,90); RED=(255,120,110); INK=(8,40,78)

def font(p,s): return ImageFont.truetype(p,s)

_ec={}
def emoji_img(ch, size):
    key=(ch,size)
    if key in _ec: return _ec[key]
    f=ImageFont.truetype(EMOJI,160)
    tmp=Image.new("RGBA",(len(ch)*180+80,240),(0,0,0,0))
    ImageDraw.Draw(tmp).text((20,10),ch,font=f,embedded_color=True)
    bb=tmp.getbbox(); tmp=tmp.crop(bb)
    sc=size/tmp.height
    tmp=tmp.resize((max(1,round(tmp.width*sc)),size),Image.LANCZOS)
    _ec[key]=tmp; return tmp

# ---- background: sea gradient (precomputed) ----
def sea(topc,botc):
    top=np.array(topc,float); bot=np.array(botc,float)
    g=np.linspace(0,1,H)[:,None]
    col=(top[None,:]*(1-g)+bot[None,:]*g)
    return np.repeat(col[:,None,:],W,axis=1).astype(np.uint8)

# deterministic bubbles
BUB=[(int((i*137)%W), (i*9931)%(H), 8+(i*7)%26, 0.6+((i*53)%40)/40) for i in range(26)]

def draw_scene(base_arr, t, phase):
    img=Image.fromarray(base_arr.copy(),"RGB").convert("RGBA")
    d=ImageDraw.Draw(img,"RGBA")
    # sun top-right
    cx,cy=W-160,250; r=88+7*math.sin(t*2.2)
    for a in range(0,360,30):
        rad=math.radians(a+t*18)
        d.line([cx+math.cos(rad)*(r+26),cy+math.sin(rad)*(r+26),
                cx+math.cos(rad)*(r+82),cy+math.sin(rad)*(r+82)], fill=(255,216,96,210), width=12)
    d.ellipse([cx-r,cy-r,cx+r,cy+r], fill=(255,214,74,255))
    # bubbles rising
    for bx,by,br,sp in BUB:
        y=(by - t*90*sp) % (H+120)
        d.ellipse([bx-br,y-br,bx+br,y+br], outline=(255,255,255,70), width=4)
        d.ellipse([bx-br*0.3,y-br*0.6,bx-br*0.3+br*0.35,y-br*0.6+br*0.35], fill=(255,255,255,90))
    # waves near bottom
    for k,(amp,wl,yoff,col) in enumerate([(26,520,0,(255,255,255,55)),(38,700,70,(190,235,255,95)),(56,940,170,(120,200,245,140))]):
        pts=[(0,H)]
        for x in range(0,W+1,14):
            pts.append((x, H*0.70+yoff+amp*math.sin(x/wl*2*math.pi + phase*(1+k*0.5))))
        pts+=[(W,H)]
        d.polygon(pts, fill=col)
    return img

# ---- card foreground (text + emoji), built once ----
def build_fg(elems):
    layer=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(layer,"RGBA")
    # measure block height
    sizes=[]; total=0; GAP=26
    for e in elems:
        if e[0]=="t":
            f=font(e[3] if len(e)>3 and e[3] else AB, e[2])
            lines=e[1] if isinstance(e[1],list) else [e[1]]
            h=int(e[2]*1.12)*len(lines); sizes.append(("t",f,lines,e)); total+=h+GAP
        else:
            im=emoji_img(e[1],e[2]); sizes.append(("e",im,None,e)); total+=im.height+GAP
    y=(H-total)//2 - 40
    for kind,obj,lines,e in sizes:
        if kind=="t":
            col=e[4] if len(e)>4 else WHITE
            for ln in lines:
                w=d.textlength(ln,font=obj)
                d.text(((W-w)/2,y),ln,font=obj,fill=col+(255,),stroke_width=10,stroke_fill=INK+(255,))
                y+=int(e[2]*1.12)
            y+=GAP
        else:
            layer.alpha_composite(obj,((W-obj.width)//2,y)); y+=obj.height+GAP
    return layer

CARDS=[
 {"bg":((150,220,250),(10,90,175)),"dur":68,"elems":[
    ("e","🏊",300),("t","ЗАПЛЫВ",150,ABL,YEL),("t","2026",150,ABL,WHITE),("t","мемы про плавание",56,AB,WHITE)]},
 {"bg":((150,220,250),(12,95,180)),"dur":66,"elems":[
    ("t","Когда сказал:",60,AB,WHITE),("t",["«зайду только","по колено»"],86,ABL,YEL),
    ("e","🏊",250),("t","...а дна больше нет",70,AB,WHITE)]},
 {"bg":((140,215,248),(8,80,165)),"dur":66,"elems":[
    ("t","Вода: +17°",72,AB,WHITE),("t","«заходи, тёплая!»",60,AB,WHITE),
    ("e","🥶",300),("t","я через 2 секунды",62,AB,YEL)]},
 {"bg":((150,220,250),(12,95,180)),"dur":70,"elems":[
    ("t","МОЙ ЗАПЛЫВ",84,ABL,YEL),("t","ожидание:",54,AB,WHITE),("e","🏊",170),
    ("t","реальность:",54,AB,WHITE),("e","🪨",170)]},
 {"bg":((140,210,245),(8,78,160)),"dur":70,"elems":[
    ("e","🛟",250),("t","доплыл до буйка",74,AB,WHITE),("t","и понял:",56,AB,WHITE),
    ("t","назад тоже плыть",88,ABL,YEL),("e","💀",150)]},
 {"bg":((150,220,250),(12,95,180)),"dur":70,"elems":[
    ("t","ПЛАН НА ЛЕТО",76,ABL,YEL),("t","+ научиться плавать",58,AB,WHITE),
    ("t","+ доплыть до буйка",58,AB,WHITE),("t","— вернуться живым",58,AB,RED)]},
 {"bg":((150,225,252),(10,90,175)),"dur":74,"elems":[
    ("e","🌊",300),("t","ЗАПЛЫВ — ЭТО ЖИЗНЬ",64,ABL,WHITE),("t","ставь лайк,",58,AB,YEL),
    ("e","👍",150),("t","если тонул как я",58,AB,YEL)]},
]

path=f"{OUT}/zaplyv_memes.mp4"
wr=imageio.get_writer(path, fps=FPS, codec="libx264", quality=8, macro_block_size=8,
                      ffmpeg_params=["-pix_fmt","yuv420p"])
gt=0.0
for ci,card in enumerate(CARDS):
    base=sea(card["bg"][0],card["bg"][1]); fg=build_fg(card["elems"])
    N=card["dur"]
    for i in range(N):
        t=gt+i/FPS; phase=t*1.7
        frame=draw_scene(base,t,phase)
        p=min(1.0,i/12); ease=1-(1-p)**3
        # fade out last 8 frames for smooth cut
        if i> N-9: ease*= (N-i)/9
        slide=int((1-min(1.0,i/12))*70)
        ff=fg.copy(); al=ff.split()[3].point(lambda v:int(v*ease)); ff.putalpha(al)
        frame.alpha_composite(ff,(0,slide))
        wr.append_data(np.array(frame.convert("RGB")))
    gt+=N/FPS
wr.close()
print("saved:", path, "| dur ~", round(sum(c['dur'] for c in CARDS)/FPS,1),"s")
