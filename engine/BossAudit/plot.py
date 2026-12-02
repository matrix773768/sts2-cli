"""Plot arm means against actual first-observation HP, one panel per outcome."""
import json
from reportlab.graphics import renderSVG
from reportlab.graphics.shapes import Drawing, Rect, Line, Circle, String
from reportlab.lib.colors import HexColor, white
from build import REPO, assets

out=REPO/"experiments/m1-rep-9a"
out.mkdir(exist_ok=True)
data=json.loads(assets.resolve("experiment-logs/rep9a/figure.json").read_bytes())
d=Drawing(930,350)
d.add(Rect(0,0,930,350,fillColor=white,strokeColor=None))
def text(x,y,s,size=10,anchor="start"):
    d.add(String(x,y,s,fontName="Helvetica",fontSize=size,textAnchor=anchor,fillColor=HexColor("#213745")))
def line(x,y,a,b,c,width=1,dashes=None):
    d.add(Line(x,y,a,b,strokeColor=HexColor(c),strokeWidth=width,strokeDashArray=dashes))
colors=["#155d7a","#a44e26","#6b529d"]
text(40,321,"Frozen Latest 8213  |  Paired Boss entrances",19)
text(40,300,"128 roots per stage. Each point is one HP condition (H0 to H3 from left to right).",11)
for i,s in enumerate(range(2,5)):
    line(43+i*91,275,61+i*91,275,colors[i],2)
    text(66+i*91,271,f"Boss {s}")
text(346,271,"Solid: greedy       Dashed: sampled (T = 1.5)")
for i,(key,title,lo,hi,step) in enumerate([("win","Pass rate (%)",0,40,10),("damage","Mean loss damage progress (%)",20,80,15),("turn","Mean terminal turn",2,8,2)]):
    x=48+306*i;y=62;w=246;h=153
    text(x,237,title,13)
    X=lambda v:x+(v-30)*w/70
    Y=lambda v:y+(v-lo)*h/(hi-lo)
    for v in range(lo,hi+1,step):
        line(x,Y(v),x+w,Y(v),"#d2dadc",.6)
        text(x-7,Y(v)-3,str(v),9,"end")
    for v in (40,60,80,100):text(X(v),y-15,str(v),9,"middle")
    text(x+w/2,24,"Mean actual entry HP (%)",11,"middle")
    for stage in range(2,5):
        for mode in (0,1):
            group=[r for r in data if r["stage"]==stage and r["mode"]==mode]
            for a,b in zip(group,group[1:]):line(X(a["x"]),Y(a[key]),X(b["x"]),Y(b[key]),colors[stage-2],1.5,[4,3] if mode else None)
            for r in group:d.add(Circle(X(r["x"]),Y(r[key]),2.4,strokeColor=HexColor(colors[stage-2]),fillColor=white if mode else HexColor(colors[stage-2])))
renderSVG.drawToFile(d,str(out/"paired.svg"))
