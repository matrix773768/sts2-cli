"""Static, reproducible figures for archived learning curves."""
import os
from pathlib import Path

from PIL import Image,ImageDraw,ImageFont

from night_paths import OUT, arm_directory, historical, read

PALETTE=("#237381","#93531d","#65549b","#0a8967","#bc4857","#435a6a")


def picture(title, panels, destination):
    w=1240
    h=100+320*len(panels)
    img=Image.new("RGB",(w,h),"#f6f9fa")
    canvas=ImageDraw.Draw(img)
    directory=Path(os.environ["WINDIR"])/"Fonts"
    heading=ImageFont.truetype(str(directory/"segoeuib.ttf"),29)
    label=ImageFont.truetype(str(directory/"segoeui.ttf"),17)
    small=ImageFont.truetype(str(directory/"segoeui.ttf"),14)
    canvas.text((46,26),title,fill="#13313c",font=heading)
    for idx,(name,axes,series) in enumerate(panels):
        if not any(len(row) for _,row in series):
            continue
        low=min(y for _,row in series for _,y in row)
        high=max(y for _,row in series for _,y in row)
        d=max(.01,(high-low)*.09)
        low-=d;high+=d
        xmax=max(axes) or 1
        left,right=112,1170
        top=116+320*idx
        base=top+200
        def point(x,y):
            return left+x/xmax*(right-left),base-(y-low)/(high-low)*(base-top)
        canvas.text((left,top-30),name,font=label,fill="#13313c")
        for i in range(5):
            y=low+(high-low)*i*.25
            _,line=point(0,y)
            canvas.line((left,line,right,line),fill="#d2dce0")
            canvas.text((left-11,line),f"{y:.2f}",font=small,anchor="rm",fill="#3e5764")
        for x in axes:
            here,_=point(x,low)
            canvas.text((here,base+9),f"{x:,}",anchor="mt",font=small,fill="#3e5764")
        for j,(tag,data) in enumerate(series):
            color=PALETTE[j]
            if not data:
                continue
            vals=[point(x,y) for x,y in sorted(data)]
            if len(vals)>1:
                canvas.line(vals,fill=color,width=3)
            for x,y in vals:
                canvas.ellipse((x-3,y-3,x+3,y+3),fill=color)
            x=left+175*j
            canvas.line((x,base+38,x+22,base+38),fill=color,width=4)
            canvas.text((x+28,base+39),tag,font=small,anchor="lm",fill="#314651")
    img.save(destination)


def value_plot():
    labels=("N1","N2","B","T1","N4","TEMP-2B T0")
    parent=arm_directory("N4")/"parent.json"
    offset=read(parent)["winner"]["step"] if parent.exists() else 0
    def series(extractor):
        result=[]
        for key in labels:
            folder=historical.OUT if key=="TEMP-2B T0" else arm_directory(key)
            values=[]
            for p in sorted((folder/"prediction").glob("[0-9]*.json")):
                a=read(p)
                values.append((int(p.stem)+(offset if key=="N4" else 0),extractor(a["outcomes"]["new"]["all"])))
            if key in ("N1","N2"):
                initial=read(historical.OUT/"prediction/32768.json")
                values.insert(0,(32768,extractor(initial["outcomes"]["new"]["all"])))
            result.append((key+" post-parent" if key=="N4" else key,values))
        return result
    steps=(0,8192,16384,32768,49152,65536)
    rmse=series(lambda x:x["absolute"]["rmse"]["value"])
    nearest=series(lambda x:x["nearest_old"]["delta_rmse"]["value"])
    battle=[]
    for key in labels:
        p=(historical.OUT if key=="TEMP-2B T0" else arm_directory(key))/"battle-screen.json"
        marks=read(p) if p.exists() else {}
        if key=="TEMP-2B T0":marks=marks.get("points",{})
        values=[(int(s)+(offset if key=="N4" else 0),r["Hard"]["compared"]["JB"]["Hard"]["mean"]) for s,r in marks.items()]
        battle.append((key+" post-parent" if key=="N4" else key,values))
    picture("TEMP-2C-NIGHT  |  matched combat value learning",[
        ("Same-root terminal HP RMSE  |  cumulative updates",steps,rmse),
        ("Nearest-old true HP gap RMSE  |  cumulative updates",steps,nearest),
        ("Matched native Hard screen: HP saved per battle vs J-B  |  cumulative updates",steps,battle),
    ],OUT/"value-curves.png")


def run_plot():
    def records(stage,key):
        p=OUT/"run"/stage/"learning.json"
        return {int(i):v for i,v in read(p).get(key,{}).items()} if p.exists() else {}
    first=records("N5","points")
    full=records("N6","evaluations")
    axes5=[0,8,16,24,max(32,max(first,default=0))]
    axes6=[0,12,24,36,max(48,max(full,default=0))]
    def wins(data,fn):
        return [(x,fn(y)) for x,y in data.items()]
    picture("TEMP-2C-NIGHT  |  native development runs",[
        ("Act I: percent of every assigned start  |  learned generation",axes5,[
            ("Act I passed",wins(first,lambda q:100*q["clears"]/q["allocated"])),
            ("Boss I reached",wins(first,lambda q:100*q["boss_reached"]/q["allocated"])),
        ]),
        ("Full run: mean floor  |  learned generation",axes6,[("All A starts",wins(full,lambda q:q["mean_floor"]))]),
        ("Full run: chapter reach by assigned A start (%)  |  learned generation",axes6,[
            ("Act II",wins(full,lambda q:100*q["act_seen"][1]/q["A_allocated"])),
            ("Act III",wins(full,lambda q:100*q["act_seen"][2]/q["A_allocated"])),
        ]),
    ],OUT/"run-curves.png")


if __name__=="__main__":
    value_plot()
    run_plot()
