"""usage: py make.py <tired|angry> <out.png>   the thumbnail: plate + the man in the mirror + cracks + Ben + text (drawn at 1920x1080)"""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
T='series/dayone/ep1/thumb/'; W,H=1920,1080
plate=Image.open(T+'plate_04531.png').convert('RGB').transpose(Image.FLIP_LEFT_RIGHT)   # filmed from the tiled side, then mirrored
# --- the frame's inside, measured from the camera (straight on): x = 960 + (X-3.335)*k
k=H/(2*1.9*math.tan(math.radians(25.5/2))); k2=k*1.9/(1.9-0.0)
X=lambda x:960-(x-3.905)*k; Y=lambda y:540-(y-1.46)*k
gx0,gx1,gy0,gy1=[int(round(v)) for v in (X(4.04)+4,X(3.20)-4,Y(1.86)+4,Y(1.14)-4)]
bg=ImageEnhance.Brightness(plate).enhance(1.25); bg=ImageEnhance.Color(bg).enhance(1.15)
def place(name,scale,cx,top,flip=False):
    im=Image.open(T+f'cards/{name}.png').convert('RGBA'); im=im.resize((int(im.width*scale),int(im.height*scale)),Image.LANCZOS)
    if flip: im=im.transpose(Image.FLIP_LEFT_RIGHT)
    L=Image.new('RGBA',(W,H)); L.alpha_composite(im.crop((0,max(0,-top),im.width,im.height)) if top<0 else im,(0,0)) if False else L.paste(im,(int(cx-im.width/2),top)); return L
# --- the man in the mirror: cold, dim glass
m=place('B'+sys.argv[1],0.62,(gx0+gx1)/2+25,205)
a=np.asarray(m,np.float32).copy(); g=a[...,:3].mean(2,keepdims=True)
a[...,:3]=(a[...,:3]*0.72+g*0.28)*np.array([0.80,0.90,0.92]); refl=Image.fromarray(a.clip(0,255).astype(np.uint8),'RGBA')
back=bg.filter(ImageFilter.GaussianBlur(5)); back=Image.blend(back,Image.new('RGB',(W,H),(40,74,78)),0.45)
glass=back.convert('RGBA'); glass.alpha_composite(refl)
# cracks from one hit, top right of his head: rays + rings, thin glass splinters shift the picture a little
rnd=random.Random(7); hx,hy=gx1-150,gy0+165
def crack(x,y,t,L,jit=.28):
    p=[(x,y)]; r=0
    while r<L:
        d=rnd.uniform(34,95); r+=d; t+=rnd.uniform(-jit,jit); x+=math.cos(t)*d; y+=math.sin(t)*d; p.append((x,y))
    return p,t
hx,hy=gx1-105,gy0+250
main=[crack(hx,hy,math.radians(q),L) for q,L in ((-78,330),(-128,300),(168,420),(118,560),(82,640),(20,150),(-30,170))]
for A,B in ((2,3),(0,1)):                       # two splinters sit a little crooked
    P,Q=main[A][0],main[B][0]; msk=Image.new('L',(W,H)); ImageDraw.Draw(msk).polygon(P[:5]+Q[:5][::-1],fill=255)
    off=Image.new('RGBA',(W,H)); off.paste(glass,(-13,9)); off=ImageEnhance.Brightness(off).enhance(1.22); glass.paste(off,(0,0),msk)
C=Image.new('RGBA',(W*2,H*2)); d=ImageDraw.Draw(C)
def seg(p,w):
    n=len(p)-1
    for i in range(n):                          # thick at the hit, thin at the tip
        q=[(p[i][0]*2,p[i][1]*2),(p[i+1][0]*2,p[i+1][1]*2)]; ww=max(3,int(w*(1-i/(n+.5)))+1)
        d.line([(x+5,y+6) for x,y in q],fill=(8,14,22,210),width=ww+4); d.line(q,fill=(232,248,252,250),width=ww)
        for x,y in q: d.ellipse((x-ww/2,y-ww/2,x+ww/2,y+ww/2),fill=(232,248,252,250))
for p,t in main:
    seg(p,15)
    for i in (2,4):
        if len(p)>i+1: seg(crack(*p[i],math.atan2(p[i+1][1]-p[i][1],p[i+1][0]-p[i][0])+rnd.choice([-.75,.75]),rnd.uniform(90,190))[0],8)
for q in range(0,360,40): seg(crack(hx,hy,math.radians(q+rnd.uniform(-12,12)),rnd.uniform(25,60))[0],8)
glass.alpha_composite(C.resize((W,H),Image.LANCZOS))
msk=Image.new('L',(W,H)); ImageDraw.Draw(msk).rectangle((gx0,gy0,gx1,gy1),fill=255)
im=bg.convert('RGBA'); im.paste(glass,(0,0),msk)
# --- vignette on the wall, a warm glow behind Ben
yy,xx=np.mgrid[0:H,0:W]; v=np.asarray(im.convert('RGB'),np.float32)
glow=np.exp(-(((xx-500)/430)**2+((yy-640)/430)**2)); left=(xx<gx0-20)
v=v*(0.72+0.62*glow[...,None]*left[...,None]+0.28*(~left)[...,None])+glow[...,None]*left[...,None]*np.array([34,26,10])
im=Image.fromarray(v.clip(0,255).astype(np.uint8)).convert('RGBA')
# --- Ben, big, with a soft shadow and a thin light edge
b=place('A',0.645,448,232); al=b.split()[3]
s=Image.new('RGBA',(W,H),(6,4,14,0)); s.putalpha(al.filter(ImageFilter.GaussianBlur(26)).point(lambda z:int(z*.75))); im.alpha_composite(s,(0,0))
e=Image.new('RGBA',(W,H),(255,240,214,0)); e.putalpha(al.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(1.2))); im.alpha_composite(e); im.alpha_composite(b)
def drop(x,y,z,rot):
    k=4; L=Image.new('RGBA',(240*k,240*k)); q=ImageDraw.Draw(L); o=lambda g,c:(q.polygon([(120*k,(30-g*1.7)*k),((76-g)*k,132*k),((164+g)*k,132*k)],fill=c),q.ellipse(((72-g)*k,(100-g)*k,(168+g)*k,(196+g)*k),fill=c))
    o(17,'#17101c'); o(0,'#8fdcff'); q.ellipse((92*k,130*k,112*k,168*k),fill='#ffffff')
    L=L.rotate(rot,Image.BICUBIC).resize((int(240*z),int(240*z)),Image.LANCZOS); im.alpha_composite(L,(int(x),int(y)))
drop(28,262,.46,38); drop(760,262,.50,-38); drop(832,372,.36,-52)
# --- text
f=ImageFont.truetype('models/assets/fonts/Nunito.ttf',178)
try: f.set_variation_by_axes([1000])
except Exception as x: print(x)
def word(t,x,y,col):
    L=Image.new('RGBA',(W,H)); q=ImageDraw.Draw(L); q.text((x+7,y+10),t,font=f,fill='#0c0612',stroke_width=24,stroke_fill='#0c0612'); q.text((x,y),t,font=f,fill=col,stroke_width=20,stroke_fill='#0c0612'); q.text((x,y),t,font=f,fill=col); im.alpha_composite(L); return f.getlength(t)
w=word('WRONG',48,-14,'#ff3b30'); word('BODY',48+w+50,-14,'#ffffff')
im=im.convert('RGB'); im.save(sys.argv[2]); print(gx0,gx1,gy0,gy1)
