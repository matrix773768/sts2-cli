"""Standalone plots from the recorded loss windows and fixed native milestones."""
import json,math
from pathlib import Path
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing,String,Line,Circle
from reportlab.lib.colors import HexColor
out=Path(__file__).resolve().parents[2]/"experiments/m1-rep-11d"
def read(name):return json.loads((out/name).read_bytes())
c=read("B-XL-curve.json");m=read("milestone.json")["arms"]
fig=Drawing(980,350)
def label(x,y,text,size=11):fig.add(String(x,y,text,fontName="Helvetica",fontSize=size,fillColor=HexColor("#213449")))
def plot(x,title,series,colors,lo,hi,dy):
    p=LinePlot();p.x=x;p.y=60;p.width=387;p.height=202;p.data=series
    p.xValueAxis.valueMin=0;p.xValueAxis.valueMax=131072;p.xValueAxis.valueStep=32768;p.xValueAxis.labels.fontSize=9
    p.yValueAxis.valueMin=lo;p.yValueAxis.valueMax=hi;p.yValueAxis.valueStep=dy;p.yValueAxis.labelTextFormat="%.2f"
    p.yValueAxis.visibleGrid=True;p.yValueAxis.gridStrokeColor=HexColor("#d4dde5")
    for i,v in enumerate(colors):p.lines[i].strokeColor=HexColor(v);p.lines[i].strokeWidth=1.4
    fig.add(p);label(x,285,title,15);label(x+145,27,"Cumulative updates")
    return p
colors=["#496e99","#23816b","#bd7630"];ks=["train_bce","dev_natural_bce","dev_group_cf_bce"]
vals=[r[k] for k in ks for r in c]
plot(55,"Terminal outcome BCE",[[(r["step"],r[k]) for r in c] for k in ks],colors,math.floor(min(vals)*20)/20,math.ceil(max(vals)*20)/20,.05)
for i,t in enumerate(["Training","Natural dev","Menu-mean dev"]):
    fig.add(Line(57+i*115,310,76+i*115,310,strokeColor=HexColor(colors[i]),strokeWidth=2));label(80+i*115,306,t,10)
points=sorted((int(k),v["rate"]) for k,v in m.items())
lo=math.floor((min(v for k,v in points)-.015)*20)/20;hi=math.ceil((max(v for k,v in points)+.015)*20)/20
plot(552,"Act 1 clear rate on 1,024 common starts",[points],["#7b548d"],lo,hi,.05)
for x,y in points:fig.add(Circle(552+x/131072*387,60+(y-lo)/(hi-lo)*202,3.3,fillColor=HexColor("#7b548d"),strokeColor=None))
renderSVG.drawToFile(fig,str(out/"learning-curves.svg"))
