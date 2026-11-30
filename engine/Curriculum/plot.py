"""Render measured fixed-panel curves against samples and end-to-end elapsed time."""
from pathlib import Path
import json
import math
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, String, Line, Rect
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib.colors import HexColor, white

RESULT=Path(__file__).resolve().parents[2]/"experiments/m1-rep-4a"
def main():
    arms=json.loads((RESULT/"ledger.json").read_bytes())["arms"]
    page=Drawing(960,620)
    page.add(Rect(0,0,960,620,fillColor=white,strokeColor=None))
    ink=HexColor("#20313d")
    def label(x,y,text,size=12):
        page.add(String(x,y,text,fontName="Helvetica",fontSize=size,fillColor=ink))
    label(26,584,"Real A10 development  |  96 fixed greedy starts",22)
    colors=[HexColor(c) for c in ("#0870a3","#ac492b","#478347")]
    for k,(name,color) in enumerate(zip(("A   B2 / 768","B   B2 / 4096","C   C+2 / 4096"),colors)):
        x=27+k*178
        page.add(Line(x,555,x+20,555,strokeColor=color,strokeWidth=2.5))
        label(x+27,551,name)
    for col,(key,scale,title,interval) in enumerate((("effective",1000,"Effective PPO decisions (thousands)",50),
                                                      ("wall_s",60,"Elapsed training time (minutes)",1))):
        left=63+472*col
        label(left,521,title,14)
        for row,(metric,title,height) in enumerate((("mean_floor","Mean floor",16),("seen","Encountered Boss 1 (runs)",50),
                                                    ("reach","Reached Act 2 (runs)",10))):
            y=386-row*155
            label(left,y+112,title)
            plot=LinePlot()
            plot.x,plot.y,plot.width,plot.height=left,y,375,94
            def point(d):
                val=d[metric]
                if metric=="seen": val=val[0]
                if metric=="reach": val=val[1]
                return d[key]/scale,val
            plot.data=[[point(d) for d in arms[k]["curves"]] for k in "ABC"]
            xmax=max(x for line in plot.data for x,_ in line)
            ymax=max(y for line in plot.data for _,y in line)
            plot.xValueAxis.valueMin=0
            plot.xValueAxis.valueMax=interval*math.ceil(xmax/interval)
            plot.xValueAxis.valueStep=interval
            plot.yValueAxis.valueMin=0
            plot.yValueAxis.valueMax=max(height,math.ceil(ymax))
            plot.yValueAxis.valueStep=max(1,round(plot.yValueAxis.valueMax/4))
            for axis in (plot.xValueAxis,plot.yValueAxis):
                axis.strokeColor=HexColor("#94a3ac")
                axis.labels.fontSize=9
            plot.yValueAxis.visibleGrid=True
            plot.yValueAxis.gridStrokeColor=HexColor("#e1e8eb")
            for j,color in enumerate(colors):
                plot.lines[j].strokeColor=color
                plot.lines[j].strokeWidth=1.8
                marker=makeMarker(("FilledCircle","FilledSquare","FilledDiamond")[j])
                marker.size=4.5
                marker.fillColor=color
                marker.strokeColor=color
                plot.lines[j].symbol=marker
            page.add(plot)
    label(27,18,"Each marker is one evaluation. Time includes collection, PPO, checkpoints and evaluation.",11)
    renderSVG.drawToFile(page,str(RESULT/"development.svg"))
if __name__=="__main__":
    main()
