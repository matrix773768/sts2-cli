"""Render the held-out dose curve and signed difference decomposition."""
from pathlib import Path
import os

from PIL import Image, ImageDraw, ImageFont
from scale_portfolio_paths import DOSES, OUT, read

PALETTE=("#2857ad","#118474","#ad5f1d")


def fonts(size,bold=False):
    path=Path(os.environ["WINDIR"])/"Fonts"/("arialbd.ttf" if bold else "arial.ttf")
    return ImageFont.truetype(str(path),size) if path.is_file() else ImageFont.load_default(size=size)


def limits(series):
    y=[float(t) for row in series for t in (row["ci95"] or [row["mean"]]) if t is not None]
    if not y:
        return -1.,1.
    lo,hi=min(min(y),0.),max(max(y),0.)
    pad=max(.1,(hi-lo)*.15)
    return lo-pad,hi+pad


def run():
    panel=read(OUT/"analysis.json")["panels"]["Hard"]
    if not panel.get("doses"):
        return
    dose=panel["doses"]
    groups=(("vs J-B",[dose[str(k)]["symmetric"]["gain"] for k in DOSES]),
            ("vs B-16384",[dose[str(k)]["vs_history"] for k in DOSES]),
            ("vs encounter route",[dose[str(k)]["vs_encounter"] for k in DOSES]))
    parts=panel["K100_components"]
    image=Image.new("RGB",(1330,620),"#f7f9fc")
    draw=ImageDraw.Draw(image)
    text="#243444"
    font=fonts(18)
    small=fonts(15)
    title=fonts(27,True)
    draw.text((25,16),f"PORTFOLIO-2B   Hard-only conditional evaluation   n={panel['roots']} roots",
              font=title,fill=text)
    def frame(left,right,heading,subtitle,series):
        top,bottom=140,494
        draw.rounded_rectangle((left,64,right,579),radius=16,fill="white",outline="#d5dfeb")
        draw.text((left+20,79),heading,font=fonts(21,True),fill=text)
        draw.text((left+20,108),subtitle,font=small,fill="#526679")
        x0,x1=left+68,right-25
        lo,hi=limits(series)
        def yy(v):
            return bottom-(v-lo)*(bottom-top)/(hi-lo)
        for i in range(6):
            v=lo+(hi-lo)*i/5
            y=yy(v)
            draw.line((x0,y,x1,y),fill="#e2e8f0")
            draw.text((x0-8,y),f"{v:.2f}",font=small,fill=text,anchor="rm")
        draw.line((x0,yy(0),x1,yy(0)),fill="#91a7be",width=2)
        return x0,x1,bottom,yy

    x0,x1,bottom,yy=frame(24,798,"Held-out performance by selection dose","Paired HP saved per battle, 95% root bootstrap",
                           [row for _,rows in groups for row in rows])
    slots=[x0+18+(x1-x0-40)*j/(len(DOSES)-1) for j in range(len(DOSES))]
    for j,k in enumerate(DOSES):
        draw.text((slots[j],bottom+12),str(k),font=font,fill=text,anchor="mt")
    for index,(label,series) in enumerate(groups):
        color=PALETTE[index]
        points=[]
        for j,row in enumerate(series):
            x=slots[j]+(index-1)*8
            y=yy(row["mean"])
            a,b=row["ci95"]
            for v in (a,b):
                draw.line((x-4,yy(v),x+4,yy(v)),fill=color,width=2)
            draw.line((x,yy(a),x,yy(b)),fill=color,width=2)
            points.append((x,y))
        draw.line(points,fill=color,width=3)
        for x,y in points:
            draw.ellipse((x-4,y-4,x+4,y+4),fill=color)
        draw.text((x0+index*195,bottom+49),label,font=font,fill=color)

    keys=[k for k in ("G","B","W","Q") if k in parts]
    x0,x1,bottom,yy=frame(817,1306,"Where model differences come from","K100 signed components, HP squared",
                           [parts[k] for k in keys])
    if not keys:
        draw.text((x0+10,292),"Insufficient within-encounter coverage",font=font,fill=text)
    for i,k in enumerate(keys):
        x=x0+(x1-x0)*(i+.5)/len(keys)
        row=parts[k]
        y=yy(row["mean"])
        color=(*PALETTE,"#334155")[i]
        draw.rectangle((x-24,min(yy(0),y),x+24,max(yy(0),y)),fill=color)
        if row["ci95"]:
            a,b=row["ci95"]
            draw.line((x,yy(a),x,yy(b)),fill="#1e293b",width=2)
            for v in (a,b):
                draw.line((x-6,yy(v),x+6,yy(v)),fill="#1e293b",width=2)
        draw.text((x,bottom+10),k,font=font,fill=text,anchor="mt")
    draw.text((843,bottom+49),"G global   B between encounters   W within",font=small,fill=text)
    image.save(OUT/"dose-and-decomposition.png")


if __name__=="__main__":
    run()
