"""Plot all development evaluations from the compact, time-indexed curve."""
from pathlib import Path
import json
import math
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib.colors import HexColor, white

out=Path(__file__).resolve().parents[2]/"experiments/m1-rep-7b1-final"
rows=json.loads((out/"curve.json").read_bytes())
figure=Drawing(1040,1050)
figure.add(Rect(0,0,1040,1050,fillColor=white,strokeColor=None))
colors=["#155F77","#AE4B22","#6C5292","#49732D"]
def label(x,y,s,size=12):
    figure.add(String(x,y,s,fontName="Helvetica",fontSize=size,fillColor=HexColor("#203840")))
def panel(col,row,title,lines,step,upper=None,lower=0):
    x=75+col*505;y=821-row*242
    hi=max(fn(r) for _,fn in lines for r in rows)
    upper=upper if upper else math.ceil(hi/step)*step
    label(x-9,y+147,title,15)
    plot=LinePlot()
    plot.x=x;plot.y=y;plot.width=410;plot.height=126
    plot.data=[[(r["decisions"]/1e6,fn(r)) for r in rows] for _,fn in lines]
    plot.xValueAxis.valueMin=0;plot.xValueAxis.valueMax=34;plot.xValueAxis.valueStep=8
    plot.yValueAxis.valueMin=lower;plot.yValueAxis.valueMax=upper;plot.yValueAxis.valueStep=step
    plot.yValueAxis.visibleGrid=True;plot.yValueAxis.gridStrokeColor=HexColor("#dce4e7")
    for axis in (plot.xValueAxis,plot.yValueAxis):
        axis.labels.fontSize=9
        axis.strokeColor=HexColor("#95a6ab")
    for i,(name,_) in enumerate(lines):
        plot.lines[i].strokeColor=HexColor(colors[i]);plot.lines[i].strokeWidth=1.3
        off=i*132
        figure.add(Rect(x+off,y-41,12,2,fillColor=HexColor(colors[i]),strokeColor=None))
        label(x+off+16,y-44,name,10)
    figure.add(plot)
label(58,1014,"REP-7B.1   /   Development panel",24)
label(58,990,"All 130 evaluations. Horizontal axes show millions of new effective PPO decisions since update 36.",13)
panel(0,0,"Battle pass rate (%)",[("Passed",lambda r:100*r["wins"]/r["fights"])],5,90,65)
panel(1,0,"Mean settled HP (deaths = 0)",[("HP",lambda r:r["hp"])],2,40,30)
panel(0,1,"Observed one-step MAE",[(k.title(),lambda r,k=k:r["single"][k]) for k in ("damage","total","block")],2)
panel(1,1,"Exact multi-step witness MAE",[(n,lambda r,k=k:r["multi"][k]) for n,k in (("Target damage","potential_damage"),("Total damage","potential_total"),("Block","potential_block"))],3)
panel(0,2,"Observed lethal classification (%)",[(k.title(),lambda r,k=k:100*r["kill"][k]) for k in ("recall","precision","fpr")],20,100)
panel(1,2,"Combination lethal classification (%)",[(k.title(),lambda r,k=k:100*r["potential_kill"][k]) for k in ("recall","precision","fpr")],20,100)
panel(0,3,"Mean absolute centered readout logit",[(k.title(),lambda r,k=k:r["readout"][k]["centered"]) for k in ("observed","search","practice")],.15)
panel(1,3,"Greedy action changed by readout (%)",[(k.title(),lambda r,k=k:100*r["readout"][k]["fraction"]) for k in ("observed","search","practice")],2)
label(58,28,"Exact witness sample sizes differ by mechanism. Individual points, denominators and cumulative training seconds are in curve.json.",11)
renderSVG.drawToFile(figure,str(out/"development.svg"))
