"""Draw the two predeclared dose series directly from the result tables."""
import math
from pathlib import Path
import json
from xml.etree import ElementTree as ET

HERE=Path(__file__).resolve().parent


def figure():
    series=[(json.loads((HERE/(name+"-results.json")).read_bytes())["by_dose"],label,color,offset)
            for name,label,color,offset in [("dev","开发","#b34d24",-7),("confirm","确认","#08676b",7)]]
    svg=ET.Element("svg",xmlns="http://www.w3.org/2000/svg",viewBox="0 0 1060 490",width="1060",height="490",role="img")
    ET.SubElement(svg,"title").text="营火二选一的独立击破率差与候选差值的两折相关性"
    ET.SubElement(svg,"style").text="text{font-family:'Microsoft YaHei','Noto Sans CJK SC',sans-serif; font-variant-numeric:tabular-nums}"
    def text(x,y,word,size=14,fill="#233849",align="start",bold=False):
        attrs={"font-size":str(size),"fill":fill,"text-anchor":align,"font-weight":"700" if bold else "400"}
        ET.SubElement(svg,"text",x=str(x),y=str(y),**attrs).text=word
    def line(x,y,u,v,color="#ced9e0",width=1):
        ET.SubElement(svg,"line",x1=str(x),x2=str(u),y1=str(y),y2=str(v),stroke=color,**{"stroke-width":str(width)})
    def dot(x,y,color):
        ET.SubElement(svg,"circle",cx=str(x),cy=str(y),r="5",fill=color,stroke="#fff")
    ET.SubElement(svg,"rect",width="1060",height="490",fill="#ffffff")
    text(36,43,"第二幕最后一个营火 · 休息与正式升级",23,bold=True)
    for i,(s,name,color,off) in enumerate(series):
        dot(765+i*135,36,color)
        text(777+i*135,41,name+"  n="+str(s[0]["n"]),15,color,bold=True)
    line(35,66,1025,66)
    m=max(abs(x)*100 for s,*_ in series for row in s for x in row["conditional"])
    top=math.ceil(m*4)/4
    for panel in (0,1):
        left=90+520*panel
        low,high=(0,1) if panel else (-top,top)
        text(left-54,107,["相对 Legacy 的独立击破率差（百分点）","升级减休息的两折相关系数"][panel],18,bold=True)
        def y(v):
            return round(376-240*(v-low)/(high-low),2)
        for j in range(5):
            val=low+(high-low)*j/4
            line(left,y(val),left+400,y(val),"#627780" if val==0 else "#dee6ea",1.3 if val==0 else 1)
            text(left-10,y(val)+5,format(val,".3f").rstrip("0").rstrip("."),14,"#455d70","end")
        for i,k in enumerate([4,8,16,32,64]):
            text(left+28+86*i,404,"K"+str(k),14,"#455d70","middle")
        for rows,name,color,off in series:
            pts=[]
            for i,r in enumerate(rows):
                x=left+28+86*i+off
                est,lo,hi=([r["fold_corr"],*r["fold_corr_ci"]] if panel else [v*100 for v in r["conditional"]])
                assert low<=lo<=est<=hi<=high
                line(x,y(lo),x,y(hi),color,1.5)
                for h in (lo,hi):
                    line(x-5,y(h),x+5,y(h),color,1.5)
                if pts:
                    line(*pts[-1],x,y(est),color,2.5)
                pts.append((x,y(est)))
            for x,v in pts:
                dot(x,v,color)
    line(35,427,1025,427)
    text(36,460,"每折每候选取前 K 场做选择，另一折 64 场兑现。误差线为按祖先重采样的 95% 区间。",15,"#455d70")
    ET.ElementTree(svg).write(HERE/"dose-response.svg",encoding="utf-8",xml_declaration=True)


if __name__=="__main__":
    figure()
