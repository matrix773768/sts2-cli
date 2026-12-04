"""Two independent variable/value charts using ReportLab's Cartesian plot engine."""
from identity import *
from reportlab.graphics.shapes import Drawing,String,Line
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.lib.colors import HexColor
from reportlab.graphics import renderSVG

colors=["#225599","#c36b13","#25816a","#884887","#c63d55","#596476"]
def plot(title,xlabel,ylabel,series,marker=False):
    drawing=Drawing(630,320)
    drawing.add(String(50,296,title,fontName="Helvetica-Bold",fontSize=15))
    drawing.add(String(50,276,ylabel,fontSize=10))
    graph=LinePlot();graph.x=57;graph.y=58;graph.width=394;graph.height=202
    graph.data=[points for name,points in series]
    graph.xValueAxis.labels.fontSize=9;graph.yValueAxis.labels.fontSize=9
    graph.xValueAxis.forceZero=True;graph.yValueAxis.forceZero=False
    graph.yValueAxis.visibleGrid=True;graph.yValueAxis.gridStrokeColor=HexColor("#e1e5e9")
    for i,(name,points) in enumerate(series):
        color=HexColor(colors[i%len(colors)]);sty=graph.lines[i]
        sty.strokeColor=color;sty.strokeWidth=1.7
        if marker:
            m=makeMarker("FilledCircle");m.size=6;m.fillColor=color;m.strokeColor=color;sty.symbol=m
        y=252-i*22;drawing.add(Line(474,y,493,y,strokeColor=color,strokeWidth=2))
        drawing.add(String(498,y-3,name,fontSize=9))
    drawing.add(graph);drawing.add(String(210,25,xlabel,fontSize=10));return drawing

def render():
    z=read(OUT/"costs-metrics.json");cache=read(OUT/"cache-contrast-metrics.json")
    point=lambda m,k:(m["arms"][k]["all"]["steps"],m["arms"][k]["all"]["hp"])
    series=[("U5313",[point(z,"A")]),("Original search",[point(z,"O")]),("Open search",[point(z,"B")]),
            ("Combo L / M / H",[point(z,k) for k in ("L","M","H")]),("Cached medium",[point(cache,"K")])]
    renderSVG.drawToFile(plot("Development battle cost and settlement HP","Native transitions per battle","Mean settlement HP",series,True),str(OUT/"search-cost.svg"))
    for tag in ("v1-main","v1-aux","actor0","actor1"):
        path=OUT/(tag+"-curve.json")
        if not path.exists():continue
        rows=read(path)["rows"];is_actor=tag.startswith("actor")
        field="train_loss" if is_actor else "train_rmse";dev="loss" if is_actor else "rmse"
        series=[("Training",[(r["step"],r[field]) for r in rows]),("Development",[(r["step"],r["dev"][dev]) for r in rows])]
        renderSVG.drawToFile(plot(tag+" training and development","Optimizer updates","Masked loss sum" if is_actor else "Net HP loss RMSE",series),str(OUT/(tag+"-curve.svg")))

if __name__=="__main__":render()
