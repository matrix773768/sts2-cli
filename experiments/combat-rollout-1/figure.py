"""Uncertainty and cost of the predeclared arms. Reads only the light result tables."""
from envro import *
import csv
def table(file):
    with (DOC/file).open(encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def plot():
    refs={'B0':'B0　更多模拟','order':'顺序局部树','target':'定向局部树','G':'G　三项菜单','G8':'G8　八项菜单','same':'原 same'}
    a={t['method']:t for t in table('FIRST.csv')if t['ref']=='rank0'and t['stratum']=='all'}
    b={t['method']:t for t in table('ONLINE.csv')if t['ref']=='rank0'and t['group']=='all'}
    cost={t['method']:float(t['ms'])for t in table('COST.csv')}
    root={t['method']:float(t['ms'])for t in table('TIMING.csv') if t['label']=='retest'}
    im=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 446" width="1160" height="446">',
        '<title>首段和整战相对 rank0 的配对均值、95% 区间及平均时间</title>',
        '<rect width="1160" height="446" rx="14" fill="#f8fafc"/>',
        '<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif">']
    def txt(x,y,s,size=16,color='#18344b',anchor='start',weight=400):
        im.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-weight="{weight}" font-size="{size}" fill="{color}">{s}</text>')
    def line(x,y,X,Y,col,width=1):
        im.append(f'<line x1="{x}" y1="{y}" x2="{X}" y2="{Y}" stroke="{col}" stroke-width="{width}" stroke-linecap="round"/>')
    txt(25,37,'与 rank0 相比，首段和整战给出不同的排序',24,weight=700)
    txt(25,65,'越靠右越好。点为均值，横线为 40 个供体的 95% 配对重抽区间。时间为首次测量。',15,'#456078')
    im.append('<rect x="16" y="211" width="1126" height="36" rx="5" fill="#ddebf7"/>')
    for i,m in enumerate(refs):
        txt(26,154+40*i,refs[m],16,weight=700 if m=='target'else 500)
    for idx,(start,title,data,lim,times,unit,col) in enumerate([
      (205,'强续战  ·  80 根  ΔU',a,1.5,root,'ms','#116f95'),
      (705,'连续重搜  ·  40 场  ΔHP',b,4.5,cost,'s','#006d5b')]):
        txt(start,101,title,17,col,weight=700)
        zero=start+126
        txt(start+310,101,'增量',15,anchor='end')
        txt(start+406,101,'平均用时',15,anchor='end')
        for v in [-lim,0,lim]:
            x=zero+126*v/lim
            txt(x,125,str(v),13,'#536a7b',anchor='middle')
            line(x,132,x,372,'#788d9a'if not v else '#d9e4ea',1.5 if not v else 1)
        for i,m in enumerate(refs):
            y=149+40*i
            point,l,h=[float(data[m][k]) for k in ('avg','low','high')]
            f=lambda x:round(zero+126*x/lim,2)
            line(f(l),y,f(h),y,col,2.8)
            for x in [l,h]:line(f(x),y-5,f(x),y+5,col,1.7)
            im.append(f'<circle cx="{f(point)}" cy="{y}" r="5.6" fill="{col}" stroke="#ffffff" stroke-width="1.3"/>')
            txt(start+310,y+5,f'{point:+.2f}',15,col,anchor='end',weight=700)
            txt(start+406,y+5,(f'{times[m]/1000:.2f}'if idx else f'{times[m]:.0f}')+' '+unit,15,anchor='end')
    line(25,383,1134,383,'#d0dce6')
    txt(26,411,f"rank0 平均每次决策 {root['rank0']:.0f} ms，每场 {cost['rank0']/1000:.2f} s。所有方案对它的两项区间都跨零。",15,'#456078')
    im+=['</g></svg>']
    export('PAIRED.svg',('\n'.join(im)+'\n').encode())
if __name__=='__main__':plot()
