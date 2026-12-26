from PIL import Image, ImageDraw, ImageFont
import math
p="C:/Congruence/viz/renders/unlit_v060_podiums_top.png"; im=Image.open(p).convert("RGB"); d=ImageDraw.Draw(im); W,H=im.size; S=W/15.4
P=lambda x,y:(W/2+(x+.6)*S,H/2-(y+1.35)*S); F=ImageFont.truetype("arial.ttf",20); G=ImageFont.truetype("arialbd.ttf",22)
def circ(r,c,dash):
    x0,y0=P(-r,r);x1,y1=P(r,-r)
    for a in range(0,360,dash): d.arc((x0,y0,x1,y1),a,a+dash*.6,fill=c,width=2)
def txt(x,y,s,c=(255,255,255),f=F,an="mm"):
    q=P(x,y); b=d.textbbox(q,s,font=f,anchor=an); d.rectangle((b[0]-5,b[1]-3,b[2]+5,b[3]+3),fill=(20,20,22)); d.text(q,s,font=f,fill=c,anchor=an)
def dim(a,b,s,dx=0,dy=0,an="mm"):
    d.line((*P(*a),*P(*b)),fill=(255,230,90),width=2)
    n=math.atan2(b[1]-a[1],b[0]-a[0])+math.pi/2
    for q in (a,b): d.line((*P(q[0]+.09*math.cos(n),q[1]+.09*math.sin(n)),*P(q[0]-.09*math.cos(n),q[1]-.09*math.sin(n))),fill=(255,230,90),width=2)
    txt((a[0]+b[0])/2+dx,(a[1]+b[1])/2+dy,s,(255,230,90),an=an)
circ(6.0,(255,90,80),3); txt(0,5.35,"6.0 m from centre: public edge, provisional",(255,120,110))
d.line((*P(-.12,0),*P(.12,0)),fill=(255,255,255),width=2); d.line((*P(0,-.12),*P(0,.12)),fill=(255,255,255),width=2); txt(.2,.3,"Ring centre",an="lm")
dim((0,0),(0,-6.0),"6.00 m to the podiums",0.1,2.6,"lm"); dim((1.75,-6.01),(1.75,-6.61),"0.60 m deep",.2,0,"lm"); dim((-.7525,-6.86),(-.1525,-6.86),"0.60",0,-.3); dim((-.1525,-6.86),(.1525,-6.86),"0.30 gap",.05,-.62); dim((.1525,-6.86),(.7525,-6.86),"0.60",0,-.3)
dim((-1.75,-9.46),(-5.95,-9.46),"Queue 4.2 m"); dim((-6.45,-7.61),(-6.45,-8.96),"1.35 m",-.1,0,"rm")
txt(-3.9,-8.28,"QUEUE  →",f=G); txt(3.0,-7.86,"EXIT  →",f=G); txt(-.9,-5.45,"1",f=G); txt(.9,-5.45,"2",f=G)
im.save(p)