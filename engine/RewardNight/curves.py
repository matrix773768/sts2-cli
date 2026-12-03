"""Draw development and PPO curves from the reconciled, full-resolution receipts."""
from night_inputs import *
from reportlab.graphics import renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing,String
from reportlab.lib.colors import HexColor

def render():
    raw=zipped(LOG/"training-curve.json.gz");dev=zipped(LOG/"development-curve.json.gz")
    d=Drawing(920,590)
    def panel(x,y,title,points,color):
        d.add(String(x,y+135,title,fontName="Helvetica-Bold",fontSize=13))
        chart=LinePlot();chart.x=x+48;chart.y=y+22;chart.width=370;chart.height=100
        chart.data=[points];chart.lines[0].strokeColor=HexColor(color);chart.lines[0].strokeWidth=1.25
        chart.xValueAxis.valueMin=0;chart.xValueAxis.valueMax=max(1,raw[-1]["u"])
        chart.xValueAxis.maximumTicks=5;chart.yValueAxis.maximumTicks=5;chart.yValueAxis.visibleGrid=True
        chart.yValueAxis.gridStrokeColor=HexColor("#dddddd");chart.yValueAxis.labelTextFormat="%g"
        d.add(chart);d.add(String(x+200,y,"PPO update",fontSize=9))
    def series(key):
        out=[]
        for pos in range(0,len(raw),16):
            chunk=raw[pos:pos+16];out.append((chunk[-1]["u"],sum(r["ppo"]["metrics"][key] for r in chunk)/len(chunk)))
        return out
    for i,(key,label) in enumerate((("mse","Critic MSE"),("kl","Approximate KL"),("entropy","Policy entropy"),("grad_norm","Gradient norm before clipping"))):
        panel((i%2)*450+5,405-(i//2)*185,label+" (16-update mean)",series(key),"#286268")
    panel(5,35,"Natural ordinary and elite fights won",[(u,q["rank"]["natural"][0]) for u,q in dev],"#9a4634")
    panel(455,35,"Mean floor across 64 natural A10 starts",[(u,q["rank"]["full"][1]) for u,q in dev],"#9a4634")
    renderSVG.drawToFile(d,str(OUT/"training-curves.svg"))
if __name__=="__main__":render()
