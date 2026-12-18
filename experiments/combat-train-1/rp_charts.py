"""Vector charts reproducible from just the small public tables."""
from pathlib import Path
import csv,html
P=Path(__file__).resolve().parent/'results'
NAMES=('W40-MC','W40-TD','W160-MC','W160-TD')
COLORS=('#345d9d','#008572','#ce7233','#903b79')
def read(k):
    with (P/k).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
class SVG:
    def __init__(self,title,height):
        self.parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 {height}" width="1120" height="{height}" role="img">',
               f'<title>{html.escape(title)}</title>','<rect width="100%" height="100%" fill="#fafbfc"/>',
               '<g font-family="Segoe UI,Microsoft YaHei,sans-serif" fill="#183146">']
        self.text(34,40,title,23)
    def text(self,x,y,label,size=14,anchor='start',color='#183146'):
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" fill="{color}">{html.escape(str(label))}</text>')
    def line(self,pts,color='#d2dce3',width=1):
        pos=' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
        self.parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="{width}" points="{pos}"/>')
    def dot(self,x,y,c,size=5,fill=True):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{size}" stroke="{c}" stroke-width="2" fill="{c if fill else "white"}"/>')
    def write(self,name):
        data=('\n'.join(self.parts+['</g></svg>'])+'\n').encode()
        path=P/name
        if path.exists():assert path.read_bytes()==data
        else:
            import os
            tmp=path.with_suffix('.stage')
            with tmp.open('xb') as f:f.write(data)
            os.rename(tmp,path)
def main():
    curves=read('curves.csv')
    fig=SVG('开发集误差随更新次数的变化',810)
    fig.text(34,69,'按训练种子分面。实心圆为选点，彩色折线从第 1,024 步起展示。第 256 步的误差另列在右侧。')
    for i,(name,c) in enumerate(zip(NAMES,COLORS)):
        fig.line([(110+i*210,99),(139+i*210,99)],c,4);fig.text(150+i*210,104,name,15)
    for j in range(3):
        seed=str(26121801+j);y0=312+218*j
        fig.text(34,y0-167,seed,15);fig.text(949,y0-167,'第 256 步',14)
        def coord(t,d):return 95+777*t/32768,y0-(d-10.7)*130
        for v in (10.8,11.2,11.6,12.0):
            x,y=coord(0,v)
            fig.line([(x,y),(872,y)]);fig.text(79,y+4,f'{v:.1f}',13,'end')
        for t in (1024,8192,16384,24576,32768):
            x,y=coord(t,10.7);fig.text(x,y+14,t,13,'middle')
        for i,(name,c) in enumerate(zip(NAMES,COLORS)):
            r=[(int(x['step']),float(x['balanced'])) for x in curves if x['name']==seed+'-'+name]
            fig.text(949,y0-138+i*31,f'{name}   {r[0][1]:.2f}',14,color=c)
            fig.line([coord(t,d) for t,d in r[1:]],c,2.2)
            fig.dot(*coord(*min(r,key=lambda x:x[1])),c,4)
    fig.text(34,797,'纵轴为精英与 Boss 等权的终局生命 RMSE，单位为 HP。各条轨迹从同一 B40 函数出发，初始误差为 20.50 HP。')
    fig.write('curves.svg')
    fig=SVG('入选检查点与末步的开发集误差',615)
    fig.text(34,73,'实心圆表示入选点，空心圆表示第 32,768 步。误差越小越好。右侧为所选更新步数。')
    def xp(v):return 295+(v-10.75)*1120
    for j in range(6):
        v=10.8+.1*j;x=xp(v)
        fig.line([(x,116),(x,563)]);fig.text(x,105,f'{v:.1f}',14,'middle')
    for j in range(3):
        seed=str(26121801+j)
        for i,(name,c) in enumerate(zip(NAMES,COLORS)):
            r=[(float(x['balanced']),int(x['step'])) for x in curves if x['name']==seed+'-'+name]
            d,t=min(r);y=138+j*150+i*32
            fig.text(35,y+5,seed);fig.text(151,y+5,name,color=c)
            x1,x2=xp(d),xp(r[-1][0]);fig.line([(x1,y),(x2,y)],c,2)
            fig.dot(x2,y,c,6,False);fig.dot(x1,y,c,4)
            fig.text(1020,y+5,t,14,'end')
    fig.text(34,596,'横轴为终局生命 RMSE，单位为 HP。每条轨迹都完成了全部更新，选点依据固定开发集。')
    fig.write('points.svg')
if __name__=='__main__':main()
