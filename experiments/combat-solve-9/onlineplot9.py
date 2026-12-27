"""Paired exploratory intervals adjacent to actual full-battle cost on the same starts."""
from common9 import *
import math
def plot():
    all_data=csvread(DOC/'TEST-SUMMARY.csv')
    seen={v['arm']:v for v in all_data if v['room']=='All'}
    bars=[r for r in all_data if r['room']=='Normal' and r['arm']!='P']
    rows=sorted(bars,key=lambda t:float(t['relative_r']))
    labels=dict(J='缩小初筛',A='只改当前',r='冻结对照',B='增加下一段',C='继承已改后段',D='按原策略估价',
                L='延后淘汰',E='加大修补预算',N='下一自主决策',M='延至下回合')
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="670" viewBox="0 0 1160 670" role="img" aria-labelledby="title desc">',
         '<title id="title">整战算力与实战省血量</title>',
         '<desc id="desc">第一批迁移组普通战，同入口实际支付差和供体重抽区间。最坏成本包括逆序复测。</desc>',
         '<rect width="1160" height="670" fill="#fafbf9"/>',
         '<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif">']
    ink='#142e3c';muted='#486371';green='#007466';risk='#a54220';grid='#d8e2e3'
    def text(x,y,value,col=ink,size=16,anchor='start',weight=400):
        svg.append(f'<text x="{x}" y="{y}" fill="{col}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{value}</text>')
    def line(x,y,i,j,c=grid,w=1):
        svg.append(f'<line x1="{x}" y1="{y}" x2="{i}" y2="{j}" stroke="{c}" stroke-width="{w}"/>')
    def axis(x):return 205+216*x/top
    def score(t):return 630+366*(t-low)/(high-low)
    top=math.ceil(max(float(v['relative_r'])for v in rows)*2)/2
    low=math.floor(min(float(v['lo'])for v in rows)*5)/5
    high=math.ceil(max(float(v['hi'])for v in rows)*5)/5
    text(32,43,'普通战增加算力，平均能省多少血',ink,26,weight=700)
    text(33,77,'88 个开局，每个供体一场。按首测整战总墙钟排序，省血为正表示候选失血更少。',muted,16)
    text(34,118,'方法',weight=600)
    text(203,118,'用时相对 r',weight=600)
    text(555,118,'最慢比 P',anchor='end',weight=600)
    text(631,118,'每场省血与 95% 配对区间（HP）',weight=600)
    text(1117,118,'均值',anchor='end',weight=600)
    for i in range(round(low*5),round(high*5)+1):
        x=score(i/5)
        text(x,151,f'{i/5:.1f}',muted,14,'middle')
        line(x,164,x,574,muted if not i else grid,2 if not i else 1)
    line(axis(1),164,axis(1),574,muted)
    text(axis(1),151,'1×',muted,14,'middle')
    for i,r in enumerate(rows):
        y=185+i*41
        a=r['arm'];k=float(r['relative_r']);v=float(r['mean'])
        peak=float(seen[a]['max_ratio'])
        col=muted if a=='r' else risk if peak>20 else green
        line(32,y+20,1120,y+20)
        text(34,y+5,a,col,17,weight=700)
        text(64,y+5,labels[a],ink,15)
        line(205,y,axis(k),y,col,11)
        text(axis(k)+9,y+5,f'{k:.2f}×',muted,14)
        text(555,y+5,f'{peak:.1f}×',col,15,'end',600)
        line(score(float(r['lo'])),y,score(float(r['hi'])),y,col,3)
        svg.append(f'<circle cx="{score(v)}" cy="{y}" r="6" fill="{col}" stroke="white" stroke-width="1.5"/>')
        text(1118,y+5,f'{v:+.3f}' if a!='r' else '0',col,16,'end',600)
    text(34,611,'橙色表示该批至少一场实测超过 20×P。最慢比 P 取整批所有场次和逆序复测的最大比值。',risk,15)
    text(34,641,'供体重抽 10,000 次。探索性区间未校正多版本比较。原生死亡会截断实际损失，药水另列。',muted,15)
    svg.append('</g></svg>')
    store(DOC/'online.svg',('\n'.join(svg)+'\n').encode())
if __name__=='__main__':plot()
