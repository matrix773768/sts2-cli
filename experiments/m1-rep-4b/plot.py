"""Render the measured development panels and audit windows using ReportLab."""
from pathlib import Path
import json
import gzip
from reportlab.graphics import renderSVG
from reportlab.graphics.shapes import Drawing, String, Rect, Line, PolyLine, Circle
from reportlab.lib.colors import HexColor

OUT=Path(__file__).resolve().parent
INK="#1d3442"; GRAY="#536673"; GRID="#dce5e8"
COLORS=["#007579","#c34920","#3449ab","#956022"]
dev=json.loads((OUT/"dev-curve.json").read_bytes())


def plot(name,title,caption,data,panels):
    width=1000; row_h=137; height=103+len(panels)*row_h
    d=Drawing(width,height)
    d.add(Rect(0,0,width,height,fillColor=HexColor("#ffffff"),strokeColor=None))
    def label(x,y,s,size=10,color=INK,font="Helvetica",align="start"):
        d.add(String(x,y,s,fontSize=size,fontName=font,fillColor=HexColor(color),textAnchor=align))
    label(34,height-31,title,20,font="Helvetica-Bold")
    label(34,height-50,caption,10,GRAY)
    for col,(key,scale,xlim,xticks,xlabel) in enumerate([
        ("total",1e6,10,range(0,11,2),"Cumulative effective decisions (millions)"),
        ("wall_s",3600,6,range(7),"Elapsed training wall clock (hours)")]):
        left=63+col*491;w=424
        label(left,height-75,xlabel,13,font="Helvetica-Bold")
        for i,(caption,lo,hi,series) in enumerate(panels):
            y=height-185-i*row_h;h=72
            label(left,y+h+18,caption,11,font="Helvetica-Bold")
            xleg=left+w
            for j,(s,_) in reversed(list(enumerate(series))):
                label(xleg,y+h+18,s,9,COLORS[j],align="end")
                xleg-=len(s)*5+16
            for t in [lo,(lo+hi)/2,hi]:
                v=y+(t-lo)/(hi-lo)*h
                d.add(Line(left,v,left+w,v,strokeColor=HexColor(GRID),strokeWidth=.65))
                label(left-7,v-3,f"{t:g}",8,GRAY,align="end")
            for t in xticks:
                v=left+t/xlim*w
                label(v,y-13,str(t),8,GRAY,align="middle")
            for j,(_,fn) in enumerate(series):
                points=[]
                def draw():
                    if len(points)>2:
                        d.add(PolyLine(points.copy(),strokeColor=HexColor(COLORS[j]),strokeWidth=1.15,fillColor=None))
                    elif points:
                        d.add(Circle(*points,1.65,fillColor=HexColor(COLORS[j]),strokeColor=None))
                    points.clear()
                for rec in data:
                    v=fn(rec)
                    if v is None:
                        draw();continue
                    assert lo-1e-8<=v<=hi+1e-8,(caption,v)
                    points.extend([left+rec[key]/scale/xlim*w,y+(v-lo)/(hi-lo)*h])
                draw()
    renderSVG.drawToFile(d,str(OUT/(name+".svg")))


def main():
    m=lambda k:lambda d:100*d[k]
    reach=lambda i:lambda d:100*d["reach"][i]/d["n"]
    plot("development","Real A10 development panel","200 greedy evaluations on the same 96 worlds. Each line connects consecutive recorded evaluations.",dev,[
        ("Full victory (%)",0,1,[("Victory",m("win_rate"))]),
        ("Reached Act 2 (%)",0,25,[("Act 2",reach(1))]),("Reached Act 3 (%)",0,3,[("Act 3",reach(2))]),
        ("Mean floor",0,20,[("floor",lambda d:d["mean_floor"])]),
        ("Natural death (%)",85,100,[("death",m("death"))]),
        ("Other endings (%)",0,15,[("time cap",m("trunc")),("unresolved",m("unresolved")),("navigation",m("navigation"))])])
    def rate(field,i):
        return lambda d:None if d[field][i] is None else d[field][i]*100
    plot("boss-curves","Four Boss stages on the fixed development worlds",
         "Encounter and unconditional pass use all 96 worlds. Conditional pass uses encountered worlds. Gaps indicate zero encounters.",dev,
         [(f"Boss {i+1} (%)",0,100,[(s,rate(k,i)) for s,k in [("encounter","seen_rate"),("pass / all","unconditional"),("pass / seen","conditional")]]) for i in range(4)])
    hist=json.loads(gzip.decompress((OUT/"pool-history.json.gz").read_bytes()))
    aud=json.loads((OUT/"training-audit.json").read_bytes());windows=aud["windows"]
    s=aud["start_pool"]; hist.insert(0,dict(total=196608,wall_s=0,**s))
    plot("curriculum","Committed online curriculum","Act and Boss counts are roots currently retained. Unique worlds count distinct seeds in the current pool.",hist,[
        ("Pool coverage",0,2600,[("roots",lambda d:d["n"]),("worlds",lambda d:d["worlds"])]),
        ("Roots by act",0,1050,[(f"Act {i}",lambda d,i=i:d["act"].get(str(i),0)) for i in (1,2,3)]),
        ("Earlier Boss roots",0,max(400,max(d["boss"].get("1",0) for d in hist)),[(f"Boss {i}",lambda d,i=i:d["boss"].get(str(i),0)) for i in (1,2)]),
        ("Later Boss roots",0,max(4,max(d["boss"].get(str(i),0) for d in hist for i in (3,4))),[(f"Boss {i}",lambda d,i=i:d["boss"].get(str(i),0)) for i in (3,4)])])
    nat=lambda key:lambda d:d["natural_A_replay"][key]
    def natural_rate(key,i):
        return lambda d:100*d["natural_A_replay"][key][i]/d["natural_A_replay"]["n"]
    def natural_cond(i):
        return lambda d:None if d["natural_A_replay"]["conditional"][i] is None else 100*d["natural_A_replay"]["conditional"][i]
    plot("natural-A","Reconstructed natural A training starts",
         "3,481 original episodes from 201 committed rollouts. Points summarize recovered runs per time window; this is a systematic subset.",windows,[
        ("Mean floor",0,16,[("floor",nat("mean_floor"))]),
        ("Reached later acts (%)",0,20,[("Act 2",natural_rate("reach",1)),("Act 3",natural_rate("reach",2))]),
        *[(f"Boss {i+1} (%)",0,100,[("encounter",natural_rate("seen",i)),("pass / all",natural_rate("passed",i)),("pass / seen",natural_cond(i))]) for i in range(4)],
        ("Natural death (%)",95,100,[("death",lambda d:100*nat("death")(d))]),
        ("Other endings (%)",0,4,[(s,lambda d,k=k:100*nat(k)(d)) for s,k in [("victory","win_rate"),("time cap","trunc"),("unresolved","unresolved"),("navigation","navigation")]])])
    series=lambda k:[(t,lambda d,t=t:d["diagnostics"][t][k]) for t in "ABC"]
    plot("stability","PPO and value diagnostics","One point per approximately 30-minute window. EV pools sample moments within each task.",windows,[
        ("Critic explained variance",-1,1,series("ev")),
        ("Approximate KL",0,max(.02,max(d["ppo"]["kl"] for d in windows)),[("KL",lambda d:d["ppo"]["kl"])]),
        ("Ratio outside clip (%)",0,15,[("clip",lambda d:d["ppo"]["clip_fraction"]*100)]),
        ("Raw gradient norm",0,max(1,max(d["grad"]["maximum"] for d in windows)),[("mean",lambda d:d["grad"]["mean"]),("max",lambda d:d["grad"]["maximum"])])])


if __name__=="__main__": main()
