"""Write a standalone calibration plot and the underlying bin table."""
import csv
from PIL import Image,ImageDraw,ImageFont
from data import E,read

def main():
    result=read(E/"confirm-metrics.gz")["results"]
    im=Image.new("RGB",(1100,520),"white")
    draw=ImageDraw.Draw(im)
    def font(n):
        try:return ImageFont.truetype("arial.ttf",n)
        except OSError:return ImageFont.load_default(size=n)
    draw.text((30,15),"Death probability on held-out builds",font=font(27),fill="#12242e")
    draw.text((30,57),"Dots group roots by predicted risk (10 bins). Area indicates root count.",font=font(17),fill="#475966")
    with (E/"calibration.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["model","bin","n","pred","obs"]);writer.writeheader()
        for model,z in result.items():
            for row in z.get("calibration",[]):writer.writerow(dict(model=model,**row))
    for j,(key,color) in enumerate([("broad","#006d77"),("mixed","#a35508"),("repeated","#814895")]):
        x=56+j*359;y=409;size=267
        draw.text((x,95),key.capitalize(),font=font(23),fill=color)
        for k in [0,.5,1]:
            xx=x+k*size;yy=y-k*size
            draw.line((x,yy,x+size,yy),fill="#dce2e6")
            draw.line((xx,y-size,xx,y),fill="#dce2e6")
            draw.text((xx-8,y+6),str(k),font=font(14),fill="#304653")
            draw.text((x-26,yy-8),str(k),font=font(14),fill="#304653")
        draw.line((x,y,x+size,y-size),fill="#667783",width=2)
        for r in result[key+"-11"]["calibration"]:
            xx=x+size*r["pred"];yy=y-size*r["obs"];a=2+1.15*r["n"]**.5
            draw.ellipse((xx-a,yy-a,xx+a,yy+a),fill=color)
    draw.text((55,468),"Horizontal: predicted death probability     Vertical: observed fraction of deaths",font=font(18),fill="#304653")
    im.save(E/"calibration.png")
if __name__=="__main__":main()
