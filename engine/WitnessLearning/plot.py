"""Render the published curves using ReportLab's standard XY line plot."""
import json
import sys
from pathlib import Path
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, String, Line
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib.colors import HexColor

COLORS = ["#206E76", "#AB4528", "#675099"]


def panel(drawing, x, title, ymax, ystep, series):
    drawing.add(String(x, 293, title, fontName="Helvetica-Bold", fontSize=14))
    plot=LinePlot()
    plot.x=x+23
    plot.y=81
    plot.width=350
    plot.height=182
    plot.data=[points for _,points in series]
    plot.xValueAxis.valueMin=0
    plot.xValueAxis.valueMax=50
    plot.xValueAxis.valueStep=10
    plot.yValueAxis.valueMin=0
    plot.yValueAxis.valueMax=ymax
    plot.yValueAxis.valueStep=ystep
    plot.yValueAxis.labelTextFormat="%g"
    plot.yValueAxis.visibleGrid=True
    plot.yValueAxis.gridStrokeColor=HexColor("#DFE4E6")
    plot.yValueAxis.gridStrokeWidth=.5
    for i,(label,_) in enumerate(series):
        paint=HexColor(COLORS[i])
        line=plot.lines[i]
        line.strokeColor=paint
        line.strokeWidth=2
        line.symbol=makeMarker("FilledCircle")
        line.symbol.size=4
        line.symbol.fillColor=paint
        line.symbol.strokeColor=paint
        y=43-i*14
        drawing.add(Line(x+25,y,x+41,y,strokeColor=paint,strokeWidth=2.5))
        drawing.add(String(x+46,y-3,label,fontName="Helvetica",fontSize=9))
    drawing.add(plot)
    drawing.add(String(x+125,57,"Complete dataset passes",fontName="Helvetica",fontSize=10))


if __name__=="__main__":
    directory=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/"experiments/m1-rep-9c0"
    stages=json.loads((directory/"learning-curves.json").read_bytes())["stages"]
    def points(get): return [(s["epoch"],get(s)) for s in stages]
    drawing=Drawing(850,320)
    panel(drawing,28,"Teacher-forced route NLL",.8,.2,[
          ("Learning worlds",points(lambda s:s["metrics"]["learning"]["subsets"]["all"]["route_nll"])),
          ("Validation worlds",points(lambda s:s["metrics"]["validation"]["subsets"]["disjoint"]["route_nll"]))])
    panel(drawing,459,"Native execution on 600 validation starts (%)",80,20,[
          (label,points(lambda s:100*s["autonomous"]["all"]["means"][k])) for label,k in (
              ("Met measured tactical effect","met_effect"),("Won complete fight","win"),("Exact physical sequence","exact_sequence"))])
    renderSVG.drawToFile(drawing,str(directory/"learning-curve.svg"))
