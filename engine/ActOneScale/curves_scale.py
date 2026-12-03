"""Plot recorded training and fixed-panel development BCE with common axes."""
import json
from pathlib import Path
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Line, String
from reportlab.lib.colors import HexColor

out=Path(__file__).resolve().parents[2]/"experiments/m1-rep-11b"
colors={"C-small-long":"#9A492C","B-large":"#436997","C-large":"#167356"}
curves={arm:json.loads((out/(arm+"-curve.json")).read_bytes()) for arm in colors}
drawing=Drawing(980,300)
def label(x,y,value,size=10,bold=False):
    drawing.add(String(x,y,value,fontName="Helvetica-Bold" if bold else "Helvetica",fontSize=size,fillColor=HexColor("#182b38")))
label(16,273,"Act 1 outcome prediction",18,True)
for i,(arm,color) in enumerate(colors.items()):
    x=516+139*i
    drawing.add(Line(x,280,x+25,280,strokeColor=HexColor(color),strokeWidth=2))
    label(x+29,276,arm)
for i,(key,title) in enumerate([("train_bce","Training BCE"),("dev_natural_bce","Natural development BCE"),("dev_group_cf_bce","Menu-mean development BCE")]):
    x=14+323*i
    label(x,233,title,13,True)
    chart=LinePlot()
    chart.x=x+35;chart.y=45;chart.width=259;chart.height=164
    chart.data=[[(r["step"],r[key]) for r in data] for data in curves.values()]
    for j,color in enumerate(colors.values()):
        chart.lines[j].strokeColor=HexColor(color);chart.lines[j].strokeWidth=1.8
    chart.xValueAxis.valueMin=0;chart.xValueAxis.valueMax=8192;chart.xValueAxis.valueStep=2048
    chart.xValueAxis.labels.fontSize=8
    vals=[r[key] for c in curves.values() for r in c]
    import math
    chart.yValueAxis.valueMin=math.floor(min(vals)*20)/20
    chart.yValueAxis.valueMax=math.ceil(max(vals)*20)/20
    chart.yValueAxis.valueStep=.05;chart.yValueAxis.labelTextFormat="%.2f"
    chart.yValueAxis.visibleGrid=True;chart.yValueAxis.gridStrokeColor=HexColor("#e0e4e7")
    drawing.add(chart)
    label(x+132,13,"Update",9)
renderSVG.drawToFile(drawing,str(out/"training-curves.svg"))
