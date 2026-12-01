"""Plot only measured development and optimizer samples using ReportLab graphics."""
import gzip
import json
import math
from pathlib import Path
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing,Rect,String
from reportlab.lib.colors import HexColor,white

out=Path(__file__).resolve().parents[2]/"experiments/m1-rep-5"
curve=json.loads((out/"curve.json").read_bytes())
with gzip.open(out/"updates.jsonl.gz","rt") as f:
    data=[json.loads(l) for l in f]
page=Drawing(1000,670)
page.add(Rect(0,0,1000,670,fillColor=white,strokeColor=None))
ink=HexColor("#253c47")
def label(x,y,s,size):
    page.add(String(x,y,s,fontName="Helvetica",fontSize=size,fillColor=ink))
def panel(x,y,title,lines):
    label(x,y+200,title,15)
    chart=LinePlot()
    chart.x,chart.y,chart.width,chart.height=x,y+39,370,135
    chart.data=[points for _,_,points in lines]
    chart.xValueAxis.valueMin=0
    chart.xValueAxis.valueMax=max(.05,max(v[0] for line in chart.data for v in line))
    chart.xValueAxis.valueStep=chart.xValueAxis.valueMax/4
    chart.xValueAxis.labelTextFormat="%.2f"
    chart.yValueAxis.valueMin=0
    chart.yValueAxis.valueMax=max(1,math.ceil(max(v[1] for line in chart.data for v in line)))
    chart.yValueAxis.valueStep=chart.yValueAxis.valueMax/4
    for axis in (chart.xValueAxis,chart.yValueAxis):
        axis.labels.fontSize=8
        axis.strokeColor=HexColor("#90a1a9")
    chart.yValueAxis.visibleGrid=True
    chart.yValueAxis.gridStrokeColor=HexColor("#dce4e7")
    for j,(name,color,_) in enumerate(lines):
        chart.lines[j].strokeColor=HexColor(color)
        chart.lines[j].strokeWidth=1.6
        page.add(Rect(x+j*105,y+12,12,2,fillColor=HexColor(color),strokeColor=None))
        label(x+j*105+16,y+9,name,9)
    page.add(chart)
label(42,625,"REP-5   /   Ironclad A10 NoSL",26)
label(42,598,"Horizontal axes show millions of new effective PPO decisions. Development uses 96 fixed greedy starts.",13)
def dev(key,index=None):
    return [(d["decisions"]/1e6,d[key] if index is None else d[key][index]) for d in curve]
panel(64,356,"Mean floor",[("Mean floor","#116e84",dev("mean_floor"))])
panel(546,356,"Runs reaching each milestone",[
    ("Act 2","#116e84",dev("reach",1)),("Act 3","#d96e33",dev("reach",2)),
    ("Victory","#7842a0",[(d["decisions"]/1e6,d["status"].get("Victory",0)) for d in curve])])
def epoch(metric):
    return [(r["step"]*4096/1e6,r["ppo"]["metrics"][metric]) for r in data]
panel(64,94,"Mean probability entropy (nats)",[
    (name,color,[(r["step"]*4096/1e6,r["ppo"]["groups"][group]["entropy"]) for r in data])
    for name,color,group in [("Full combat","#116e84","full_combat"),("Outside","#d96e33","outside"),("Practice","#7842a0","specialist")]])
panel(546,94,"Critic and future-readout errors",[("Scalar MSE","#116e84",epoch("mse")),("Future MSE*","#d96e33",epoch("future_mse"))])
label(42,48,"* Future error averages the five selected-action targets after scaling by their running standard deviations.",10)
label(42,29,"The development curve serves model selection. Independent seeds and estimates are archived separately.",10)
renderSVG.drawToFile(page,str(out/"training.svg"))
