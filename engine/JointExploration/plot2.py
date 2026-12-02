"""Render paired mean differences and their world-bootstrap intervals from frozen JSON."""
import json, math, sys
from pathlib import Path
from reportlab.graphics import renderSVG
from reportlab.graphics.shapes import Drawing, Rect, Line, String, Circle
from reportlab.lib.colors import HexColor

def main(folder):
    values=json.loads((folder/"confirm-stats.json").read_bytes())["panels"]["all"]["paired"]
    pairs=["D-C","E-C","F-D","D-B","F-B","D-G","F-G","M-B"]
    labels=["D - C   Add sampling","E - C   Change scale","F - D   Scale with sampling",
            "D - B   Fixed guidance","F - B   Adaptive guidance","D - G   Fixed vs neutral",
            "F - G   Adaptive vs neutral","M - B   Frozen mixture"]
    drawing=Drawing(740,316)
    def word(x,y,text,size=9,color="#273747",bold=False):
        drawing.add(String(x,y,text,fontName="Helvetica-Bold" if bold else "Helvetica",fontSize=size,fillColor=HexColor(color)))
    drawing.add(Rect(0,0,740,316,fillColor=HexColor("#ffffff"),strokeColor=None))
    word(14,291,"Paired differences on 640 fresh natural worlds",16,bold=True)
    word(14,272,"Mean per world and 95% paired world-bootstrap interval",10)
    for i,label in enumerate(labels):word(14,225-24*i,label)
    for metric,x0,width,tick,title in (("routes",191,228,1,"Distinct physical routes"),
                                      ("new_ABCDEFG",471,227,.1,"New observed frontier points")):
        items=[values[p][metric] for p in pairs]
        lo=math.floor(min(0,min(v["ci"][0] for v in items))/tick)*tick
        hi=math.ceil(max(0,max(v["ci"][1] for v in items))/tick)*tick
        def x(q):return x0+width*(q-lo)/(hi-lo)
        word(x0,248,title,11,bold=True)
        for i in range(round((hi-lo)/tick)+1):
            value=lo+i*tick
            drawing.add(Line(x(value),47,x(value),238,strokeColor=HexColor("#728596" if abs(value)<1e-8 else "#e2e8eb"),strokeWidth=1))
            word(x(value)-3,32,f"{value:.1f}" if tick<1 else str(round(value)),8)
        for i,v in enumerate(items):
            y=228-i*24;lower,upper=v["ci"];color="#147c78" if lower>0 else "#ab583e" if upper<0 else "#4a5d75"
            drawing.add(Line(x(lower),y,x(upper),y,strokeWidth=2,strokeColor=HexColor(color)))
            drawing.add(Circle(x(v["mean"]),y,3.2,strokeColor=HexColor(color),fillColor=HexColor(color)))
    renderSVG.drawToFile(drawing,str(folder/"paired-confirmation.svg"))
if __name__=="__main__":main(Path(sys.argv[1]))
