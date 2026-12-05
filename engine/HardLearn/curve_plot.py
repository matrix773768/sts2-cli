"""Plot teacher-specific public C prediction error from the checkpoint ledgers."""
from pathlib import Path
import os
import math

from PIL import Image, ImageDraw, ImageFont

from learn_paths import OUT,ROOMS

COLORS={"A":"#096879","B":"#a74a1b"}


def plot(curves):
    if not curves:
        return False
    img=Image.new("RGB",(1260,600),"#f7f9f9")
    draw=ImageDraw.Draw(img)
    fonts=Path(os.environ["WINDIR"])/"Fonts"
    head=ImageFont.truetype(str(fonts/"segoeuib.ttf"),32)
    label=ImageFont.truetype(str(fonts/"segoeui.ttf"),20)
    small=ImageFont.truetype(str(fonts/"segoeui.ttf"),17)
    draw.text((50,28),"Development C prediction error by room",fill="#17343c",font=head)
    draw.text((50,72),"Each line is evaluated against its own frozen continuation policy.",fill="#3f5559",font=label)
    for j,room in enumerate(ROOMS):
        left,right=81+616*j,588+616*j
        top,bottom=151,475
        selected={key:[(r["step"],r["dev"]["Hard"][room]["rmse"]) for r in d["checkpoints"]]
                  for key,d in curves.items()}
        last=max(x for ps in selected.values() for x,_ in ps) or 512
        low=math.floor(min(y for ps in selected.values() for _,y in ps)*2)/2
        high=math.ceil(max(y for ps in selected.values() for _,y in ps)*2)/2
        high=max(high,low+1.)
        tx=lambda v:left+v/last*(right-left)
        ty=lambda v:bottom-(v-low)/(high-low)*(bottom-top)
        draw.text((left,111),f"{room} RMSE (HP)",font=label,fill="#17343c")
        tick=low
        while tick<=high:
            y=ty(tick)
            draw.line((left,y,right,y),fill="#d6e1e2")
            draw.text((left-11,y),f"{tick:g}",font=small,fill="#3f5559",anchor="rm")
            tick+=.5
        for n in (0,2048,4096,8192,12288,16384):
            if n<=last:
                draw.text((tx(n),bottom+14),f"{n:,}",font=small,fill="#3f5559",anchor="mt")
        draw.text(((left+right)/2,bottom+45),"Optimizer updates",font=label,fill="#17343c",anchor="mt")
        for arm,series in selected.items():
            xy=[(tx(x),ty(y)) for x,y in series]
            color=COLORS[arm]
            if len(xy)>1:
                draw.line(xy,fill=color,width=4)
            for x,y in xy:
                draw.ellipse((x-4,y-4,x+4,y+4),fill=color)
    for i,(arm,curve) in enumerate(curves.items()):
        x=55+i*420
        draw.line((x,563,x+36,563),fill=COLORS[arm],width=5)
        draw.text((x+48,563),f"J-{arm} / {curve['teacher']} labels",font=label,fill="#17343c",anchor="lm")
    img.save(OUT/"learning-curves.png")
    return True
