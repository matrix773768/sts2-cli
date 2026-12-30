"""Generate the three small static figures from the committed numeric tables."""
from envcx import *
import csv
from html import escape
def data(name):
    with (DOC/(name+'.csv')).open(encoding='utf8')as f:return list(csv.DictReader(f))
ink='#102935';pale='#e1e9ed';muted='#475e69'
col={'V0':'#8699a2','fit':'#bd5b22','V4':'#00766b','same':'#627984','more':'#5365a1','rank0':'#99415e','P':'#655989'}
def svg(title,desc,plots,footer,name):
    q=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="430" viewBox="0 0 960 430" role="img">',
       '<title>'+escape(title)+'</title><desc>'+escape(desc)+'</desc>',
       '<rect width="960" height="430" fill="white"/>',
       '<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif">']
    def label(x,y,s,size=14,weight=400,color=muted,align='start'):
        q.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{align}">{escape(str(s))}</text>')
    def line(x,y,u,v,c=pale,w=1):
        q.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{c}" stroke-width="{w}"/>')
    label(42,43,title,24,700,ink);label(42,76,desc,15)
    if plots:
        import math
        ks=list(plots['V4']);ys=[z for v in plots.values()for z in v.values()]
        step=2 if max(ys)-min(ys)>4 else .1 if max(ys)-min(ys)<.6 else .4
        lo=math.floor(min(ys)/step)*step;hi=math.ceil(max(ys)/step)*step
        if hi-lo<step*3:lo-=step
        Y=lambda y:327-(y-lo)*195/(hi-lo)
        for i in range(1+round((hi-lo)/step)):
            y=lo+i*step
            label(90,Y(y)+5,f'{y:.1f}',13,400,muted,'end');line(105,Y(y),893,Y(y))
        for j,k in enumerate(ks):label(107+780*j/(len(ks)-1),354,k,15,500,ink,'middle')
        for j,(m,r)in enumerate(plots.items()):
            c=col[m];points=[(107+780*i/(len(ks)-1),Y(r[b]))for i,b in enumerate(ks)]
            line(52+164*j,105,84+164*j,105,c,4);label(92+164*j,110,m,15,600,c)
            for (x,y),(u,v)in zip(points,points[1:]):line(x,y,u,v,c,3)
            for x,y in points:q.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{c}" stroke="white" stroke-width="1"/>')
        label(497,381,'每侧预定深查手数（等距列出实测档）',13,400,muted,'middle')
    else:
        rows=data('TIME')
        names=['P','same','fit','V4','more','rank0']
        tab={(r['m'],r['pass_id']):r for r in rows}
        maxval=max(float(z['ms'])for z in rows)
        for j,m in enumerate(names):
            x=tab[m,'ms'];a=float(x['ms']);b=float(tab[m,'repeat']['ms']);y=122+43*j
            label(105,y+5,m,15,700,col[m],'end')
            for v,d,c in [(a,-8,col[m]),(b,3,'#c4d2d8')]:
                q.append(f'<rect x="121" y="{y+d}" width="{335*v/maxval}" height="8" fill="{c}"/>')
            label(482,y+5,f'{a/1000:.3f} / {b/1000:.3f}',15,600,ink)
            label(642,y+5,f"{float(x['hp']):.2f} HP",15,600,ink)
            label(752,y+5,x['win']+' / 32 胜',15,600,ink)
            label(915,y+5,x['exceed']+' / '+tab[m,'repeat']['exceed'],14,500,muted,'end')
        label(92,376,'彩色条表示首次整战均时，灰条表示逆序复计。右侧依次为秒、结算生命、胜场与两次超过 20×P 的场数。',13)
    label(40,412,footer,14,400,muted)
    q+=['</g></svg>']
    export(name+'.svg',('\n'.join(q)+'\n').encode())
def main():
    labels=['V0','fit','V4']
    a=data('PREDICT')
    p={m:{int(x['k']):float(x['mae'])for x in a if x['g']=='h'and x['scope']=='fixed32'and x['m']==m}for m in labels}
    svg('固定未查手牌的平均绝对误差','同一批 219 根，两侧均有 32 个不同来源可查。数值越低越好。',p,
        '每个根在所有预算下评分相同目标。0 手时 V4 退回 V1，fit 退回原浅价。','PRICE')
    s=data('GRID')
    p={m:{int(x['k']):float(x['avg'])for x in s if x['scope']=='all'and x['dest']=='p'and x['m']==m}for m in labels}
    svg('两条候选之间的平均错选代价','同一批 63 根，每根 4 次展示。横轴是额度，来源不足的根按实际完成数保留。数值越低越好。',p,
        '以另一个积分域的高密度搜索为参照。图中 V0 也正常结算已查点。各档之间的线仅用于引导阅读。','REGRET')
    svg('完整整战的平均耗时与结果','32 个历史开发供体，各一场。每种方法按自己的实际观察重新决策。',None,
        '两轮使用相同入口，不增加独立样本。正式策略保持冻结。','WALL')
if __name__=='__main__':main()
