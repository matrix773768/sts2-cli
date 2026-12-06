"""Scientific curves from native ability and prospective prediction ledgers."""
from PIL import Image,ImageDraw

from dose_paths import DOSES,OUT,read
import loop1_plot as plot


def main():
    a=read(OUT/"analysis.json")
    f=read(OUT/"fit-progress.json")
    old=read(OUT/"E4-archived.json")
    plot.COLORS={"JB":"#849298","E4":"#52677f","E16":"#157b70","E64":"#a24d2d"}
    image=Image.new("RGB",(1265,820),plot.BG)
    draw=ImageDraw.Draw(image)
    draw.text((59,27),"Training dose and prospective generalization",fill=plot.INK,font=plot.TITLE)
    draw.text((59,66),"Every next-generation trace is measured before learning its 512 roots.",fill=plot.INK,font=plot.BODY)
    plot.legend(draw,41)
    for panel,(metric,title) in enumerate((("abs_rmse","Next-generation C absolute error"),
                                          ("CC_RMSE","Next-generation CC error"),
                                          ("near_RMSE","Next-generation near-tie CC error"))):
        j=panel%2
        i=panel//2
        x=84+609*j
        y=136+353*i
        lines=[]
        for arm in ("JB","E4","E16","E64"):
            series=[(int(g),r["summary"][arm]["all"][metric]) for g,r in sorted(a["gen_metrics"].items(),key=lambda v:int(v[0]))]
            lines.append((arm,[(x,y) for x,y in series if y is not None],[],[]))
        plot.panel(draw,(x,y,x+500,y+236),lines,title,"Generation","RMSE (HP)")
    series=[]
    for arm in ("E4","E16","E64"):
        screens=old["screens"] if arm=="E4" else [read(p) for p in sorted(OUT.glob(f"screen-{arm}-??.json"))]
        score=[(r["gen"],r["result"]["panels"]["Hard"]["summary"]["Hard"]) for r in screens]
        err=list(zip(*(s["ci95"] for _,s in score),strict=True))
        series.append((arm,[(g,s["gain"]) for g,s in score],list(err[0]),list(err[1])))
    plot.panel(draw,(693,489,1193,725),series,"Hard O96 screen gain","Generation","HP / battle",zero=0)
    image.save(OUT/"dose-and-generalization.png")

    image=Image.new("RGB",(1265,442),plot.BG)
    draw=ImageDraw.Draw(image)
    draw.text((59,29),"Within-generation learning at matched doses",fill=plot.INK,font=plot.TITLE)
    draw.text((59,66),"G1 shares the same initialization. Later generations have dose-specific parents.",fill=plot.INK,font=plot.BODY)
    plot.legend(draw,41)
    for j,(key,label) in enumerate((("abs_rmse","Absolute C error"),("CC_RMSE","CC difference error"))):
        x=84+609*j
        lines=[(a_,[(r["epoch"],r["summary"]["all"][key]) for r in a["within"]["1"][a_]],[],[])
               for a_ in DOSES]
        plot.panel(draw,(x,132,x+500,350),lines,label,"Presentations in G1","RMSE (HP)")
    image.save(OUT/"within-generation.png")


if __name__=="__main__":
    main()
