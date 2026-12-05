"""Publication-size PNG drawn from the verified warm repeats."""
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from fast1_paths import ARMS, OUT


def graph(summary, optimized, filename='scaling.png', lanes=(1,8,16)):
    img=Image.new('RGB',(1320,570),'white')
    draw=ImageDraw.Draw(img)
    fonts=Path(os.environ['WINDIR'])/'Fonts'
    normal=ImageFont.truetype(str(fonts/'segoeui.ttf'),21)
    small=ImageFont.truetype(str(fonts/'segoeui.ttf'),17)
    head=ImageFont.truetype(str(fonts/'segoeuib.ttf'),26)
    palette=['#126b83','#ad561c','#6b4b93']

    def line(a,b,color,dashed):
        if not dashed:
            draw.line((a,b),fill=color,width=4)
            return
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        for pos in range(0,math.ceil(length),16):
            end=min(length,pos+9)
            draw.line((a[0]+dx*pos/length,a[1]+dy*pos/length,
                       a[0]+dx*end/length,a[1]+dy*end/length),fill=color,width=3)

    for j,(metric,title) in enumerate([('worlds_s','Verified Act I runs / second'),('cpu_fight','Job CPU seconds / fight')]):
        left,right=77+j*650,624+j*650
        top,base=92,421
        data=[(arm,mode,[summary[f'{arm}/{n}/{mode}']['warm'] for n in lanes])
              for arm in ARMS for mode in ('original',optimized)]
        high=max(max(p['repeats']) if metric=='worlds_s' else p[metric] for _,_,points in data for p in points)
        tick=10**math.floor(math.log10(high/4))
        tick=next(s*tick for s in (1,2,2.5,5,10) if s*tick>=high/4)
        ceil=tick*math.ceil(high/tick)
        xx=lambda n:left+(n-min(lanes))*(right-left)/max(1,max(lanes)-min(lanes))
        yy=lambda v:base-v/ceil*(base-top)
        draw.text((left,24),title,font=head,fill='#152d36')
        for i in range(round(ceil/tick)+1):
            y=yy(i*tick)
            draw.line((left,y,right,y),fill='#d7e0e3',width=1)
            draw.text((left-11,y),f'{i*tick:g}',font=small,fill='#455a63',anchor='rm')
        for n in lanes:
            draw.text((xx(n),base+13),str(n),font=small,fill='#455a63',anchor='mt')
        draw.text(((left+right)//2,base+43),'Independent lanes',font=normal,fill='#243d46',anchor='mt')
        for arm,mode,points in data:
            color=palette[list(ARMS).index(arm)]
            prev=None
            for n,p in zip(lanes,points):
                x,y=xx(n),yy(p[metric])
                if metric=='worlds_s':
                    lo,hi=min(p['repeats']),max(p['repeats'])
                    draw.line((x,yy(lo),x,yy(hi)),fill=color,width=2)
                    for v in (lo,hi):
                        draw.line((x-4,yy(v),x+4,yy(v)),fill=color,width=2)
                if prev:
                    line(prev,(x,y),color,mode=='original')
                draw.ellipse((x-4,y-4,x+4,y+4),fill='white' if mode=='original' else color,outline=color,width=2)
                prev=x,y
    for i,arm in enumerate(ARMS):
        x=83+i*165
        draw.line((x,522,x+34,522),fill=palette[i],width=5)
        draw.text((x+42,522),arm,font=normal,fill='#243d46',anchor='lm')
    draw.text((610,522),'Dashed = original     Solid = optimized     Whiskers = repeat range',font=small,fill='#455a63',anchor='lm')
    img.save(OUT/filename)
