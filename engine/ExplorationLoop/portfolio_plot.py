"""Visualize marginal fixed-world research ceilings."""
from PIL import Image,ImageDraw
from portfolio_paths import OUT,read
import loop1_plot as p

def draw():
    plots=read(OUT/"analysis.json")["panels"]
    p.COLORS={"Diversity":"#197264","Random":"#59758e","Rank":"#9b572f"}
    im=Image.new("RGB",(1265,828),p.BG)
    d=ImageDraw.Draw(im)
    d.text((59,27),"Historical portfolio hindsight gain",fill=p.INK,font=p.TITLE)
    d.text((59,68),"Archived developer fights. Each portfolio contains J-B.",fill=p.INK,font=p.BODY)
    p.legend(d,46)
    for i,(name,title) in enumerate((("Hard","Hard 1,024"),("Natural","Natural 481"),
                                     ("HardScreen","Hard screen 256"),("NaturalScreen","Natural screen 128"))):
        x=84+609*(i%2)
        y=136+352*(i//2)
        rows=plots[name]["curves"]["compatible_expanded"]["curve"]
        series=[]
        for label in p.COLORS:
            q=[(r["K"],r["random_mean"] if label=="Random" else r["diversity" if label=="Diversity" else "by_global_rank"]["gain"])
               for r in rows]
            series.append((label,q,[],[]))
        p.panel(d,(x,y,x+500,y+240),series,title,"Policy count","HP / battle",zero=0)
    im.save(OUT/"portfolio-marginal.png")

if __name__=="__main__":
    draw()
