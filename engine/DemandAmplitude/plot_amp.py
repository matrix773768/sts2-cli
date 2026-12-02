"""Render the sampled amplitude response curves from the locked native summaries."""
from pathlib import Path
import json,sys
from reportlab.graphics import renderSVG
from reportlab.graphics.shapes import Drawing,Rect,String,Line,Circle
from reportlab.lib.colors import HexColor

def main(folder):
    panel={p:json.loads((folder/(p+"-results.json")).read_bytes())["panels"]["all"] for p in ("dev","confirm")}
    fig=Drawing(860,300)
    def color(c):return HexColor(c)
    def label(x,y,s,size=9,weight=False):
        fig.add(String(x,y,s,fontName="Helvetica-Bold" if weight else "Helvetica",fontSize=size,fillColor=color("#263d48")))
    def line(x,y,xx,yy,c,width=1):fig.add(Line(x,y,xx,yy,strokeColor=color(c),strokeWidth=width))
    fig.add(Rect(0,0,860,300,fillColor=color("#ffffff"),strokeColor=None))
    label(18,278,"Demand amplitude, fixed nine-goal sampling",15,True)
    label(18,259,"Development: 128 worlds (circles). Independent confirmation: 384 worlds (squares).",10)
    levels=["0","0.5","1","2","4","8"]
    for j,(metric,title,low,high,step) in enumerate([("rate","Strict success vs alpha 1 (pp)",-4,2,1),
        ("attack_response","Damage gain: high vs low target",-1,3,1),("defense_response","HP loss saved: tight vs loose budget",-.5,2,.5)]):
        left=38+286*j;right=left+235;bottom=47;top=214
        yp=lambda v:bottom+(v-low)*(top-bottom)/(high-low)
        xp=lambda i:left+12+i*(right-left-24)/5
        label(left-12,233,title,10,True)
        for i in range(round((high-low)/step)+1):
            v=low+i*step;y=yp(v)
            line(left,y,right,y,"#98abb5" if v==0 else "#e0e7e9");label(left-21,y-3,format(v,"g"),8)
        for i,k in enumerate(levels):label(xp(i)-4,31,k,8)
        for name,col in [("dev","#8397a5"),("confirm","#086c69")]:
            z=panel[name];previous=None
            for i,k in enumerate(levels):
                t="s"+k
                if t not in z["arms"]:continue
                m=z["arms"][t]
                v=(m[metric]-z["arms"]["s1"][metric])*100/z["n"] if metric=="rate" else m[metric]/z["n"]
                x=xp(i);y=yp(v)
                if previous:line(*previous,x,y,col,1.1)
                previous=(x,y)
                if name=="dev":fig.add(Circle(x,y,3,strokeColor=color(col),fillColor=color("#ffffff")))
                else:fig.add(Rect(x-2.7,y-2.7,5.4,5.4,strokeColor=color(col),fillColor=color(col)))
        label(left+57,13,"Tested alpha levels",8)
    renderSVG.drawToFile(fig,str(folder/"amplitude-curves.svg"))
if __name__=="__main__":main(Path(sys.argv[1]))
