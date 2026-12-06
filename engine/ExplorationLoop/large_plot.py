"""Plot matched pre-fit/post-fit evidence and original O96 screens."""
from PIL import Image, ImageDraw

from large_paths import OUT, read
import loop1_plot as p


def generation_panel(draw, box, series, title, ylabel, last, **kwargs):
    p.panel(draw, box, series, title, "Generation", ylabel, **kwargs)
    left, _, right, bottom = box
    for i in range(1, last+1, 2):
        x=left+(right-left)*i/last
        draw.text((x,bottom+12),str(i),fill=p.INK,font=p.BODY,anchor="ma")


def curves():
    ledger=read(OUT/"generation-progress.json")["points"]
    if not ledger:
        return
    p.COLORS={"J-B":"#768695","Pre-fit":"#b0602d","Post-fit":"#0a7069","K16":"#8d4177"}
    im=Image.new("RGB",(1265,826),p.BG)
    d=ImageDraw.Draw(im)
    d.text((59,27),"K16 large closed-loop learning",fill=p.INK,font=p.TITLE)
    d.text((59,67),"Prediction lines share labels within a generation. O96 screens are separate fights.",
           fill=p.INK,font=p.BODY)
    for j,(label,selector) in enumerate((("Absolute C error","abs_RMSE"),
                                         ("Within-root CC error","CC_RMSE"),
                                         ("Near-tie CC error","near_CC_RMSE"))):
        a=84+609*(j%2)
        b=136+350*(j//2)
        series=[]
        for name,key in (("J-B","J-B"),("Pre-fit","production"),("Post-fit","after")):
            values=[(q["gen"],q["training"]["report"]["all"]["prediction"][key][selector]) for q in ledger]
            series.append((name,values,[],[]))
        generation_panel(d,(a,b,a+500,b+240),series,label,"RMSE (HP)",ledger[-1]["gen"])
    fight=[(x["gen"],x["evaluation"]["panels"]["Hard"]["summary"]["Hard"]) for x in ledger]
    lo,hi=list(map(list,zip(*(y["ci95"] for _,y in fight),strict=True)))
    scores=[("K16",[(0,0),*((i,y["gain"]) for i,y in fight)],lo,hi)]
    generation_panel(d,(693,486,1193,726),scores,"Hard O96 development gain","HP / battle",
                     ledger[-1]["gen"],zero=0)
    for j,(name,color) in enumerate(p.COLORS.items()):
        x=806+j*99
        d.line((x,42,x+16,42),fill=color,width=3)
        d.text((x+21,33),name,fill=p.INK,font=p.BODY)
    im.save(OUT/"learning-and-ability.png")


if __name__=="__main__":
    curves()
