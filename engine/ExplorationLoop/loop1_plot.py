"""Draw experimental curves using the repository's Pillow plotting approach."""
from math import ceil, floor
from pathlib import Path
import os

from PIL import Image, ImageDraw, ImageFont

from loop1_paths import OUT,read


COLORS={"FIX":"#52677f","LOOP-L":"#157b70","LOOP-H":"#a24d2d"}
INK="#263644"
GRID="#dfe6ea"
BG="#f8fafb"
FONTS=Path(os.environ["WINDIR"])/"Fonts"
TITLE=ImageFont.truetype(str(FONTS/"segoeuib.ttf"),28)
HEAD=ImageFont.truetype(str(FONTS/"segoeuib.ttf"),20)
BODY=ImageFont.truetype(str(FONTS/"segoeui.ttf"),15)


def panel(draw,box,series,title,xlabel,ylabel,*,zero=None):
    l,t,r,b=box
    draw.text((l,t-29),title,font=HEAD,fill=INK)
    span_x=max(x for _,points,_,_ in series for x,_ in points)
    nums=[y for _,points,lo,hi in series for _,y in points]+[y for _,_,lo,hi in series for y in lo+hi]
    if zero is not None:nums.append(zero)
    spread=max(nums)-min(nums)
    step=max(.25,ceil(spread/1.5)/4)
    low=floor(min(nums)/step)*step
    high=max(low+step,ceil(max(nums)/step)*step)
    def xpix(x):return l+(r-l)*x/max(span_x,1)
    def ypix(y):return b-(b-t)*(y-low)/(high-low)
    draw.rectangle((l,t,r,b),fill="#ffffff",outline=GRID)
    for j in range(5):
        value=low+(high-low)*j/4
        y=ypix(value)
        draw.line((l,y,r,y),fill=GRID)
        draw.text((l-8,y),f"{value:.2f}",fill=INK,font=BODY,anchor="rm")
    ticks=list(range(0,int(span_x)+1,2)) if xlabel=="Generation" else [span_x*j/4 for j in range(5)]
    for x in ticks:
        draw.text((xpix(x),b+12),f"{x:.0f}",fill=INK,font=BODY,anchor="ma")
    if zero is not None:
        y=ypix(zero)
        draw.line((l,y,r,y),fill="#8695a1",width=1)
    for name,points,lo,hi in series:
        color=COLORS[name.split("/")[0]]
        if lo and hi:
            tips=[(xpix(p[0]),ypix(x)) for p,x in zip(points[-len(lo):],lo,strict=True)]
            tails=[(xpix(p[0]),ypix(x)) for p,x in zip(points[-len(hi):],hi,strict=True)]
            for (x,y),(_,y2) in zip(tips,tails,strict=True):
                draw.line((x,y,x,y2),fill=color,width=1)
        xy=[(xpix(x),ypix(y)) for x,y in points]
        faded=name.endswith("/before")
        for start,end in zip(xy,xy[1:]):
            draw.line((*start,*end),fill=color,width=1 if faded else 3)
        for x,y in xy:
            rad=2 if faded else 3
            draw.ellipse((x-rad,y-rad,x+rad,y+rad),fill="#ffffff" if faded else color,outline=color)
    draw.text(((l+r)/2,b+36),xlabel,fill=INK,font=BODY,anchor="ma")
    draw.text((l-9,t-3),ylabel,fill=INK,font=BODY,anchor="rb")


def legend(draw,top):
    for j,(arm,color) in enumerate(COLORS.items()):
        x=875+j*100
        draw.line((x,top+7,x+14,top+7),fill=color,width=3)
        draw.text((x+19,top),arm,fill=INK,font=BODY)


def product():
    ledger=read(OUT/"analysis.json")["curves"]
    img=Image.new("RGB",(1265,830),BG)
    d=ImageDraw.Draw(img)
    d.text((59,29),"Greedy O96 development ability",fill=INK,font=TITLE)
    d.text((59,66),"Intervals resample source worlds. Positive HP means less loss than J-B.",fill=INK,font=BODY)
    legend(d,41)
    for i,(kind,title,ref) in enumerate((("hard","Hard",0),("ordinary","Ordinary",-.25))):
        for j,(scale,label,factor) in enumerate((("wall","Cumulative research time (min)",60),
                                                ("groups","Cumulative training groups",1))):
            l=84+609*j
            t=134+352*i
            series=[]
            for arm,raw in ledger.items():
                if not raw:continue
                pts=[(0,0),*((p[scale]/factor,p[kind]["gain"]) for p in raw)]
                lo,hi=map(list,zip(*(p[kind]["ci95"] for p in raw),strict=True))
                series.append((arm,pts,lo,hi))
            panel(d,(l,t,l+500,t+241),series,f"{title} paired gain",label,"HP",zero=ref)
    img.save(OUT/"ability-curves.png")

    img=Image.new("RGB",(1265,435),BG)
    d=ImageDraw.Draw(img)
    d.text((59,29),"Finite-exposure C learning curves",fill=INK,font=TITLE)
    d.text((59,66),"Open markers in the left panel mark values before that generation's updates.",fill=INK,font=BODY)
    legend(d,41)
    left=[]
    right=[]
    for arm,raw in ledger.items():
        if not raw:continue
        for mode in ("before","after"):
            left.append((arm+"/"+mode,[(p["generation"],p["current_"+mode]["abs_rmse"]) for p in raw],[],[]))
        right.append((arm,[(p["generation"],p["historical"]["cc_rmse"]) for p in raw],[],[]))
    panel(d,(84,132,584,350),left,"Current-generation C absolute error","Generation","RMSE (HP)")
    panel(d,(693,132,1193,350),right,"Fixed historical O96 candidate-pair error","Generation","RMSE (HP)")
    img.save(OUT/"learning-curves.png")


if __name__=="__main__":
    product()
