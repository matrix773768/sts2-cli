"""Vector curve of actual measured construction time. All 106 cases at each checkpoint."""
from common9 import *
from statistics import mean,median
from fractions import Fraction as F
def draw():
    rows=csvread(DOC/'CURVE.csv')
    lines=[]
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 550" width="980" height="550" role="img" aria-labelledby="title desc">',
        '<title id="title">取消达标停点后，更多计算能省多少血</title>',
        '<desc id="desc">同一批 106 个开发入口，80 次修补平均 4.977 HP，256 次平均 4.938 HP。横轴是实测平均构造时间。</desc>',
        '<rect width="100%" height="100%" fill="#fafbf9"/>',
        '<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" fill="#122a36">']
    def text(x,y,string,size=15,color='#173643',align='start',bold=400):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{align}" font-weight="{bold}">{string}</text>')
    def line(x,y,u,v,color='#d5dfe1',style=''):
        parts.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{color}" {style}/>')
    X=lambda t:88+842*t/3400
    Y=lambda h:442-317*(h-4.9)/0.6
    text(45,46,'取消达标停点后，前几次修补的收益最大',25,bold=700)
    text(46,79,'固定首段 · 106 个可完整计价的开发开局 · 每个点使用同一批开局，标注为允许的修补次数',16)
    text(43,109,'期望战损（HP）',14)
    for i in range(7):
        v=4.9+i/10
        line(88,Y(v),930,Y(v))
        text(75,Y(v)+5,f'{v:.1f}',14,align='end')
    for t in range(0,3400,500):
        line(X(t),442,X(t),449)
        text(X(t),468,str(t),14,align='middle')
    baseline=mean(float(F(x['old_ev']))for x in csvread(DOC/'FIXED.csv'))
    line(88,Y(baseline),930,Y(baseline),'#a94c2f','stroke-width="2" stroke-dasharray="7 5"')
    text(922,Y(baseline)-9,f'原停点均值 {baseline:.3f}',16,'#a94c2f','end')
    points=[]
    for t in (0,1,4,16,64,80,128,256):
        z=[r for r in rows if int(r['limit'])==t]
        assert len(z)==len(set(k['j']for k in z))==106
        avg=mean(int(r['total_ns'])for r in z)/1e6
        ev=mean(int(r['U'])for r in z)/1e9
        lines.append(dict(limit=t,n=len(z),ms=avg,median_ms=median(int(r['total_ns'])for r in z)/1e6,
            mean_upper=ev,attempts=sum(int(r['tries'])for r in z),edits=sum(int(r['accepted'])for r in z),
            work=sum(int(r['work'])for r in z)))
        points.append((X(avg),Y(ev),t,ev))
    data=' '.join(f'{x},{y}'for x,y,t,h in points)
    parts.append(f'<polyline points="{data}" fill="none" stroke="#087866" stroke-width="3.5"/>')
    for x,y,t,h in points:
        parts.append(f'<circle cx="{x}" cy="{y}" r="5.5" fill="#087866" stroke="white" stroke-width="1.5"/>')
        text(x+(-14 if t in (4,64) else 10),y+(18 if t==4 else -12),str(t),15,'#006053','middle',600)
        if t in (0,16,80,256):text(x+19,y+8,f'{h:.3f}',14)
    text(930,501,'平均构造及修补时间（毫秒）',15,align='end')
    text(44,530,'单机实测，含下界构造。未计冻结首段、独立复核与进程启动。曲线只表示固定首段的离线定价。',14,'#495e64')
    parts.append('</g></svg>')
    store(DOC/'cost.svg',('\n'.join(parts)+'\n').encode())
    table('BUDGET.csv',lines)
if __name__=='__main__':draw()
