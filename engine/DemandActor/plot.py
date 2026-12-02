"""Render frozen-confirmation response curves with ReportLab (no experiment dependencies)."""
import json,sys
from pathlib import Path
from statistics import mean
from reportlab.graphics.shapes import Drawing,String,Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics import renderSVG
from reportlab.lib.colors import HexColor
root=Path(__file__).resolve().parents[2]/"experiments/m1-rep-9d0"
if len(sys.argv)>1:root=Path(sys.argv[1])
data=json.loads((root/"responses.json").read_text())["confirmation"]["curve"]
drawing=Drawing(790,281)
colors=["#4C5564","#B05C22","#136D72"]
def label(x,y,s,size=10,bold=False,color="#263442"):
    drawing.add(String(x,y,s,fontName="Helvetica-Bold" if bold else "Helvetica",fontSize=size,fillColor=HexColor(color)))
for tag,color,x in zip("ABC",colors,(35,233,452)):
    drawing.add(Rect(x,249,18,3,strokeWidth=0,fillColor=HexColor(color)))
    label(x+24,246,{"A":"A   Frozen Latest 8213","B":"B   Neutral demand","C":"C   Dynamic demand"}[tag],11)
for x,axis,field,title,subtitle in [(57,"a","damage","Enemy HP damage","Minimum damage requested"),(450,"l","loss","Player HP lost","Allowed HP loss")]:
    plot=LinePlot();plot.x=x;plot.y=63;plot.width=287;plot.height=137
    plot.data=[]
    for tag in "ABC":
        points=data[tag]
        vals=sorted({r[axis] for r in points})
        plot.data.append([(v,mean(r[field] for r in points if r[axis]==v)) for v in vals])
    plot.xValueAxis.valueSteps=vals
    for i,color in enumerate(colors):
        plot.lines[i].strokeColor=HexColor(color);plot.lines[i].strokeWidth=2
        plot.lines[i].strokeDashArray=[3,2] if i==0 else None
    plot.yValueAxis.visibleGrid=1;plot.yValueAxis.gridStrokeColor=HexColor("#DEE4E5")
    for ax in (plot.xValueAxis,plot.yValueAxis):
        ax.labels.fontSize=9;ax.strokeColor=HexColor("#ADB9BC")
    label(x,217,title,14,True);label(x,28,subtitle,11)
    drawing.add(plot)
renderSVG.drawToFile(drawing,str(root/"response-curves.svg"))
