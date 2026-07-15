# -*- coding: utf-8 -*-
"""Анимационный реелс «Сплав на байдарке» — рисованный мультик (без надписей).
Гэг: спокойная гребля -> перекат -> переворот -> болтается в воде. MP4 1080x1920."""
import os, math, numpy as np
from PIL import Image, ImageDraw
import imageio.v2 as imageio

OUT="/Users/mac/Desktop/eco/reels_video"; os.makedirs(OUT, exist_ok=True)
W,H,FPS=1080,1920,25
DUR=17.0
WATER_Y=int(H*0.50)

def lerp(a,b,t): return a+(b-a)*max(0,min(1,t))
def rot(px,py,cx,cy,ang):
    s,c=math.sin(ang),math.cos(ang); dx,dy=px-cx,py-cy
    return (cx+dx*c-dy*s, cy+dx*s+dy*c)

# ---------- background ----------
_sky=None
def sky_base():
    global _sky
    if _sky is not None: return _sky
    top=np.array((150,205,245),float); bot=np.array((205,240,255),float)
    g=np.linspace(0,1,WATER_Y)[:,None]
    col=(top[None,:]*(1-g)+bot[None,:]*g)
    arr=np.zeros((H,W,3),np.uint8)
    arr[:WATER_Y]=np.repeat(col[:,None,:],W,axis=1).astype(np.uint8)
    _sky=arr; return _sky

def wave_y(x,t,rough):
    return (WATER_Y
            + 10*math.sin(x/120 - t*2.0)
            + rough*22*math.sin(x/60 + t*3.4)
            + rough*10*math.sin(x/33 - t*5.1))

def draw_bg(t, rough, cam):
    img=Image.fromarray(sky_base().copy()).convert("RGBA")
    d=ImageDraw.Draw(img,"RGBA")
    # sun
    cx,cy=W-170,235; r=92
    for a in range(0,360,30):
        rad=math.radians(a+t*16)
        d.line([cx+math.cos(rad)*(r+24),cy+math.sin(rad)*(r+24),
                cx+math.cos(rad)*(r+78),cy+math.sin(rad)*(r+78)],fill=(255,214,96,200),width=12)
    d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(255,212,72,255))
    # birds
    for bi in range(3):
        bx=(W*0.2 + bi*160 - t*26)%(W+200)-100; by=180+bi*46+8*math.sin(t*1.5+bi)
        d.line([bx-22,by,bx,by-14],fill=(60,70,90,220),width=6); d.line([bx,by-14,bx+22,by],fill=(60,70,90,220),width=6)
    # distant green shore with trees
    sh=WATER_Y-46
    d.rectangle([0,sh,W,WATER_Y],fill=(96,168,92,255))
    for i in range(-1,14):
        tx=(i*90 - (cam*0.25)%90);
        d.polygon([(tx,sh+6),(tx+34,sh-40),(tx+68,sh+6)],fill=(58,138,74,255))
    # water body
    d.rectangle([0,WATER_Y,W,H],fill=(44,150,170,255))
    # moving surface streaks + wave crests
    for layer,(al,st,amp) in enumerate([(60,150,1.0),(45,240,0.8),(70,360,0.6)]):
        for x in range(-20,W+20,26):
            y=wave_y(x,t,rough)+layer*70
            d.line([x,y,x+14,y],fill=(255,255,255,al),width=5)
    # foam whitecaps when rough
    if rough>0.5:
        for x in range(0,W,70):
            y=wave_y(x+cam*0.0,t,rough)
            d.ellipse([x-10,y-8,x+10,y+4],fill=(255,255,255,int(120*(rough-0.4))))
    return img

# ---------- kayak + paddler sprite ----------
def kayak_sprite(phase, paddler=True, wet=False):
    S=Image.new("RGBA",(520,380),(0,0,0,0)); d=ImageDraw.Draw(S,"RGBA")
    cx,cy=260,250
    hullcol=(232,104,28,255) if not wet else (200,90,24,255)
    # hull (pointed both ends)
    d.polygon([(cx-190,cy),(cx-150,cy-30),(cx+150,cy-30),(cx+190,cy),
               (cx+150,cy+30),(cx-150,cy+30)],fill=hullcol)
    d.line([(cx-190,cy),(cx+190,cy)],fill=(255,190,120,220),width=4)
    # cockpit
    d.ellipse([cx-52,cy-40,cx+40,cy-6],fill=(40,30,26,255))
    if paddler:
        # torso (life vest)
        d.ellipse([cx-40,cy-118,cx+18,cy-30],fill=(245,196,40,255))
        d.line([(cx-10,cy-108),(cx-10,cy-48)],fill=(180,140,20,255),width=5)
        # head + helmet
        hx,hy=cx-11,cy-140
        d.ellipse([hx-26,hy-26,hx+26,hy+26],fill=(255,214,170,255))
        d.pieslice([hx-28,hy-30,hx+28,hy+16],180,360,fill=(210,60,52,255))
        # paddle
        ang=math.radians(26*math.sin(phase))
        gx,gy=cx-8,cy-84; plen=150
        (ax,ay)=rot(gx-plen,gy,gx,gy,ang); (bx,by)=rot(gx+plen,gy,gx,gy,ang)
        d.line([(ax,ay),(bx,by)],fill=(60,42,30,255),width=12)
        for ex,ey in [(ax,ay),(bx,by)]:
            d.ellipse([ex-20,ey-30,ex+20,ey+30],fill=(70,150,210,255))
        # arms
        d.line([(cx-12,cy-92),(gx,gy)],fill=(255,214,170,255),width=12)
    return S

def head_sprite(dizzy_t):
    S=Image.new("RGBA",(180,180),(0,0,0,0)); d=ImageDraw.Draw(S,"RGBA")
    hx,hy=90,95
    d.ellipse([hx-30,hy-30,hx+30,hy+30],fill=(255,214,170,255))
    d.pieslice([hx-32,hy-34,hx+32,hy+12],180,360,fill=(210,60,52,255))
    # dizzy spiral eyes (X)
    for ox in (-13,13):
        d.line([hx+ox-7,hy-6,hx+ox+7,hy+6],fill=(60,40,30,255),width=4)
        d.line([hx+ox-7,hy+6,hx+ox+7,hy-6],fill=(60,40,30,255),width=4)
    d.arc([hx-12,hy+6,hx+12,hy+22],200,340,fill=(120,60,50,255),width=5)
    return S

def splash(img,x,y,amt):
    d=ImageDraw.Draw(img,"RGBA")
    for i in range(int(18*amt)):
        a=math.radians(i*(360/ max(1,int(18*amt))))
        rr=40+ (i*13)%90
        px,py=x+math.cos(a)*rr, y-abs(math.sin(a))*rr*1.3
        d.ellipse([px-10,py-10,px+10,py+10],fill=(255,255,255,200))

# ---------- timeline ----------
CAPS=11.4                      # capsize moment
def rough_at(t):
    if t<4.5: return 0.25
    if t<7.5: return lerp(0.25,1.0,(t-4.5)/3.0)
    if CAPS-0.8<t<CAPS+0.4: return 1.3
    return 1.0

path=f"{OUT}/baidarka_splav.mp4"
wr=imageio.get_writer(path,fps=FPS,codec="libx264",quality=8,macro_block_size=8,
                      ffmpeg_params=["-pix_fmt","yuv420p"])
N=int(DUR*FPS)
kx=W*0.42
for f in range(N):
    t=f/FPS; rough=rough_at(t); cam=t*80
    img=draw_bg(t,rough,cam)
    ky=wave_y(kx,t,rough)-8
    slope=(wave_y(kx+40,t,rough)-wave_y(kx-40,t,rough))/80
    tilt=math.atan(slope)*0.8 + math.radians(4*math.sin(t*3))
    # rocks drifting toward paddler (world coords)
    for rw in (900,1500,2200):
        rx=rw-cam
        if -120<rx<W+120:
            ry=wave_y(rx,t,rough)+30
            ImageDraw.Draw(img,"RGBA").ellipse([rx-70,ry-46,rx+70,ry+40],fill=(96,96,104,255))
            ImageDraw.Draw(img,"RGBA").ellipse([rx-40,ry-40,rx-6,ry-14],fill=(140,140,150,255))
    if t<CAPS:
        spr=kayak_sprite(t*7.0,paddler=True)
        ang=tilt
        s=spr.rotate(math.degrees(-ang),expand=True,resample=Image.BICUBIC)
        img.alpha_composite(s,(int(kx-s.width/2),int(ky-s.height*0.62)))
    elif t<CAPS+0.8:
        p=(t-CAPS)/0.8
        spr=kayak_sprite(0,paddler=True,wet=True)
        ang=tilt+math.radians(lerp(0,200,p))
        s=spr.rotate(math.degrees(-ang),expand=True,resample=Image.BICUBIC)
        img.alpha_composite(s,(int(kx-s.width/2),int(ky-s.height*0.62+p*40)))
        if 0.25<p<0.6: splash(img,kx,ky,1.4)
    else:
        # upside-down empty kayak drifting + floating dizzy head + lost paddle
        spr=kayak_sprite(0,paddler=False,wet=True).rotate(180,expand=True,resample=Image.BICUBIC)
        hb=6*math.sin(t*2.2)
        img.alpha_composite(spr,(int(kx-spr.width/2+70),int(ky-spr.height*0.30+hb)))
        hd=head_sprite(t)
        hyb=ky-40+8*math.sin(t*2.6)
        img.alpha_composite(hd,(int(kx-140),int(hyb-90)))
        # floating paddle
        pd=Image.new("RGBA",(320,80),(0,0,0,0)); dd=ImageDraw.Draw(pd,"RGBA")
        dd.line([(20,40),(300,40)],fill=(60,42,30,255),width=12)
        for ex in (20,300): dd.ellipse([ex-16,10,ex+16,70],fill=(70,150,210,255))
        pd=pd.rotate(8*math.sin(t*1.6),expand=True,resample=Image.BICUBIC)
        img.alpha_composite(pd,(int(kx+120),int(ky-30+6*math.sin(t*2.0))))
        # weak thumbs-up rises near end
        if t>DUR-3.0:
            rise=min(1.0,(t-(DUR-3.0))/0.8)
            tux=int(kx-118); tuy=int(ky- lerp(-20,70,rise))
            th=Image.new("RGBA",(120,160),(0,0,0,0)); td=ImageDraw.Draw(th,"RGBA")
            td.ellipse([30,60,95,150],fill=(255,214,170,255))         # fist
            td.rounded_rectangle([54,6,86,74],radius=16,fill=(255,214,170,255))  # thumb
            th=th.rotate(-8,expand=True)
            img.alpha_composite(th,(tux,tuy-120))
    wr.append_data(np.array(img.convert("RGB")))
wr.close()
print("saved:",path,"| ~",DUR,"s")
