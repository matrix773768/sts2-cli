"""Plot measured learning curves and C-domain death calibration."""
from collections import defaultdict
import math
from PIL import Image,ImageDraw,ImageFont
from common import *
from budget import receipts
def main():
    r=read(E/"confirmation.gz");im=Image.new("RGB",(1200,600),"white");d=ImageDraw.Draw(im)
    def font(n):
        try:return ImageFont.truetype("arial.ttf",n)
        except OSError:return ImageFont.load_default(size=n)
    def txt(pos,s,n=16,color="#253a44"):d.text(pos,s,font=font(n),fill=color)
    txt((40,20),"Learning on known encounters and calibration on unseen species",28)
    txt((40,70),"Development joint NLL",21);txt((630,70),"Observed death probability on domain C",21)
    colors=["#076e70","#a2470b","#645196"]
    groups=defaultdict(list)
    for v in receipts():
        if not v["pilot"] and v["epochs"]==8 and v["mode"]=="both":groups[v["width"],v["n"]].append(v["curves"][-1][1])
    vals=[v for vs in groups.values() for v in vs];low=math.floor(min(vals)*20)/20;high=math.ceil(max(vals)*20)/20
    x=lambda n:80+math.log(n/25000)/math.log(12)*430
    y=lambda v:454-(v-low)/(high-low)*315
    for i in range(5):
        v=low+(high-low)*i/4;yy=y(v);d.line((80,yy,510,yy),fill="#dce4e8");txt((29,yy-9),f"{v:.2f}")
    for n in [25000,100000,300000]:txt((x(n)-23,466),f"{n//1000}k")
    txt((120,501),"Training prefix (8 epochs, log scale)")
    for idx,width in enumerate([128,384,800]):
        points=[]
        for (w,n),vs in sorted(groups.items()):
            if width!=w:continue
            xx=x(n);yy=y(sum(vs)/len(vs));d.line((xx,y(max(vs)),xx,y(min(vs))),fill=colors[idx],width=3)
            d.ellipse((xx-4,yy-4,xx+4,yy+4),fill=colors[idx]);points.append((xx,yy))
        if len(points)>1:d.line(points,fill=colors[idx],width=2)
        txt((53+idx*160,552),["Small","Medium","Large"][idx],17,colors[idx])
    for v in (0,.25,.5,.75,1.):
        xx=685+425*v;yy=454-315*v;d.line((685,yy,1110,yy),fill="#dce4e8")
        txt((641,yy-9),f"{v:g}");txt((xx-7,466),f"{v:g}")
    d.line((685,454,1110,139),fill="#71808a",width=2)
    for j,mode in enumerate(["id","both","mechanism"]):
        bins=r["models"][f"{mode}-128-100000-19-8"]["calibration"]["C"]
        for _,n,p,o in bins:
            xx=685+425*p;yy=454-315*o;rad=2+math.sqrt(n)*.7
            d.ellipse((xx-rad,yy-rad,xx+rad,yy+rad),outline=colors[j],width=2)
        txt((650+j*167,552),["ID","Mechanism + ID","Mechanism"][j],17,colors[j])
    txt((720,501),"Predicted probability (100k, seed 19)")
    im.save(E/"learning-calibration.png")
if __name__=="__main__":main()
