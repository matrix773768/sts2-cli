"""Render the three recorded BCE series with the bundled ReportLab runtime."""
import json
from pathlib import Path
from reportlab.graphics import renderSVG
from reportlab.graphics.shapes import Drawing,Line,String,PolyLine,Circle
from reportlab.lib.colors import HexColor
out=Path(__file__).resolve().parents[2]/"experiments/m1-rep-11a"
rows=json.loads((out/"training-curves.json").read_bytes())
drawing=Drawing(900,270)
def label(x,y,s,size=10,color="#202d39",font="Helvetica"):
    drawing.add(String(x,y,s,fontName=font,fontSize=size,fillColor=HexColor(color)))
label(12,242,"Act 1 evaluator learning curves",19,font="Helvetica-Bold")
for j,(arm,color) in enumerate([("B","#226b8b"),("C","#ae5121")]):
    drawing.add(Line(550+j*160,249,571+j*160,249,strokeColor=HexColor(color),strokeWidth=2))
    label(577+j*160,244,arm+("  Natural" if arm=="B" else "  Natural + forks"))
for i,(key,title) in enumerate([("train_bce","Training BCE"),("dev_natural_bce","Development natural BCE"),("dev_cf_bce","Development group-mean fork BCE")]):
    left=42+i*297;width=235;y0=43;height=140
    label(left-24,202,title,13,font="Helvetica-Bold")
    def xy(step,value):return left+(step-256)/1792*width,y0+(value-.52)/.14*height
    for tick in [.52,.56,.60,.64]:
        _,y=xy(256,tick);label(left-29,y-3,f"{tick:.2f}",9)
        drawing.add(Line(left,y,left+width,y,strokeColor=HexColor("#d8e1e5"),strokeWidth=.6))
    for tick in [256,1024,2048]:label(xy(tick,.52)[0]-9,26,str(tick),9)
    label(left+87,8,"Update",9)
    for arm,color in [("B","#226b8b"),("C","#ae5121")]:
        series=[xy(r["step"],r[key]) for r in rows if r["arm"]==arm]
        drawing.add(PolyLine([v for point in series for v in point],strokeColor=HexColor(color),strokeWidth=2))
        for x,y in series:drawing.add(Circle(x,y,1.9,fillColor=HexColor(color),strokeColor=None))
renderSVG.drawToFile(drawing,str(out/"training-curves.svg"))
