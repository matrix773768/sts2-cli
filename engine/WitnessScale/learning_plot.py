"""Render the frozen learning and native-development curve rows."""
from pathlib import Path
import json
import sys
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing,String,Line
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib.colors import HexColor


def draw(directory):
    rows=json.loads((directory/"learning-curves.json").read_bytes())["stages"]
    drawing=Drawing(860,320)
    charts=[("Native tactical effect on 600 validation starts (%)",10,50,10,
             lambda r:100*r["free"]["met_effect"]/r["free"]["routes"]),
            ("Paired development wins vs. frozen Latest 8213", -15,15,5,
             lambda r:r["dev"]["wins"]-rows[0]["dev"]["wins"])]
    for n,(title,low,high,increment,get) in enumerate(charts):
        x=30+n*428
        drawing.add(String(x,287,title,fontName="Helvetica-Bold",fontSize=13))
        p=LinePlot();p.x=x+25;p.y=73;p.height=183;p.width=342
        p.data=[[(r["epoch"],get(r)) for r in rows if r["series"]==model] for model in ("old","new")]
        p.xValueAxis.valueMin=0;p.xValueAxis.valueMax=50;p.xValueAxis.valueStep=10
        p.yValueAxis.valueMin=low;p.yValueAxis.valueMax=high;p.yValueAxis.valueStep=increment
        p.xValueAxis.joinAxisMode="bottom"
        p.yValueAxis.visibleGrid=True;p.yValueAxis.gridStrokeColor=HexColor("#DCE3E4")
        for i,(color,label) in enumerate((("#9F542F","REP-9C.0  /  2,400 routes"),("#126E76","REP-9C.1  /  7,845 routes"))):
            line=p.lines[i];line.strokeColor=HexColor(color);line.strokeWidth=2
            line.symbol=makeMarker("FilledCircle");line.symbol.size=4
            line.symbol.fillColor=line.symbol.strokeColor=HexColor(color)
            ypos=27-13*i
            drawing.add(Line(x+22,ypos,x+40,ypos,strokeColor=HexColor(color),strokeWidth=2))
            drawing.add(String(x+46,ypos-3,label,fontName="Helvetica",fontSize=9))
        drawing.add(p)
        drawing.add(String(x+125,45,"Complete dataset passes",fontName="Helvetica",fontSize=10))
    return drawing


if __name__=="__main__":
    directory=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/"experiments/m1-rep-9c1"
    renderSVG.drawToFile(draw(directory),str(directory/"learning-curve.svg"))
