"""Render paired effects entirely from the archived tables, without any model or game runtime."""
from domain9 import *
import csv,math,io
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont

OUT=HERE/'results'
def values(name):
    with (OUT/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
def collect():
    rows=values('paired.csv')
    ix={(r['arm'],r['control'],r['panel']):r for r in rows if r['scope']=='all' and r['run']=='mean'}
    j=values('joint_summary.csv')
    q={(r['arm'],r['panel']):r for r in j if r['metric']=='B_minus_A' and r['run']=='mean'}
    h=lambda a,b:[ix[a,b,p] for p in ('primary','replica')]
    jh=lambda a:[q[a,p] for p in ('primary','replica')]
    return [
        ('M999-P  vs  V7','主比较',h('M999-P','V7')),
        ('M999-P  vs  原选牌','历史动作参照',h('M999-P','history')),
        ('M999  vs  V999','去掉方差监督',h('M999','V999')),
        ('M999-N  vs  M999','逐敌调整训练权重',h('M999-N','M999')),
        ('M999-P  vs  M999-N','加入组内差值',h('M999-P','M999-N')),
        ('Hybrid  vs  V7','保留正常监督，增加 H 辅助',h('Hybrid','V7')),
        ('M999-P','合并选牌用极差归一化',jh('M999-P')),
        ('直接 H8','合并选牌用极差归一化',jh('H8')),
        ('直接 N8','合并选牌用极差归一化',jh('N8'))]

@lru_cache(None)
def font(pt,bold):
    path=Path(os.environ['SystemRoot'])/'Fonts'/('msyhbd.ttc' if bold else 'msyh.ttc')
    return ImageFont.truetype(str(path),pt*2)
def render():
    data=collect()
    bg='#ffffff';ink='#102d44';muted='#496478';line='#dde6ed';cols=['#006a77','#a44920']
    scale=max(abs(float(r[k])) for _,_,pair in data for r in pair for k in ('lo','hi'))
    half=math.ceil(scale*2)/2
    img=Image.new('RGB',(2160,2056),bg)
    d=ImageDraw.Draw(img)
    def text(x,y,s,size=16,color=ink,b=False,anchor='lm'):
        d.text((int(2*x),int(2*y)),s,fill=color,font=font(size,b),anchor=anchor)
    def stroke(x,y,X,Y,c,w=1):d.line((2*x,2*y,2*X,2*Y),fill=c,width=round(w*2))
    def box(x,y,X,Y,c):d.rectangle((2*x,2*y,2*X,2*Y),fill=c)
    def point(x,y,r,c):
        d.ellipse((2*x-2*r,2*y-2*r,2*x+2*r,2*y+2*r),fill=c)
    text(38,39,'REPLAY-9    正常满血选牌的配对收益',27,ink,True)
    text(38,79,'右侧表示节省战损，左侧表示额外损失。横线为按世界重抽样的 95% 区间。',16,muted)
    for x,c,t in [(803,cols[0],'首批'),(926,cols[1],'换键')]:
        point(x,41,5,c);text(x+13,41,t,16,c,True)
    x0,x1=341,816
    def xx(v):return x0+(v+half)/(2*half)*(x1-x0)
    text(38,121,'逐敌选择',17,ink,True)
    text(923,121,'平均节省 HP',15,muted,True,'mm')
    box(21,145,1059,227,'#eef7f7')
    box(21,653,1059,693,'#eef3f8')
    text(38,673,'两敌只选一次     /     采用极差归一化，相对直接平均 HP 的变化',16,ink,True)
    for i in range(-2,3):
        v=i*half/2
        x=xx(v)
        text(x,121,str(round(v,2)) if i else '0',14,muted,False,'mm')
        for lo,hi in [(145,648),(698,947)]:stroke(x,lo,x,hi,'#8298a9' if not i else line,1.5 if not i else 1)
    for i,(name,label,pair) in enumerate(data):
        y=186+i*84+(49 if i>=6 else 0)
        text(38,y-12,name,17,ink,True);text(38,y+13,label,14,muted)
        for j,r in enumerate(pair):
            yy=y-12+24*j;c=cols[j]
            mid,lo,hi=(float(r[k]) for k in ('delta','lo','hi'))
            stroke(xx(lo),yy,xx(hi),yy,c,2.2)
            for x in (xx(lo),xx(hi)):stroke(x,yy-4,x,yy+4,c,1.5)
            point(xx(mid),yy,5,c)
            text(927,yy,f'{mid:+.3f}',17,c,True,'mm')
        if i not in (5,8):stroke(34,y+42,1046,y+42,line)
    stroke(34,953,1046,953,line)
    text(38,980,'两个面板共用世界、模型和菜单，只更换战斗键。每个训练种子分别选择后再平均。',14,muted)
    text(38,1005,'直接 H8 使用独立高生命战斗选牌。直接 N8 只用另一批正常满血战斗选牌。',14,muted)
    buf=io.BytesIO()
    img.save(buf,'PNG',compress_level=6)
    return buf.getvalue()
if __name__=='__main__':
    dest=OUT/'effects.png'
    v=render()
    if dest.exists():assert v==dest.read_bytes()
    else:
        gate(50000000,False)
        tmp=dest.with_suffix('.stage')
        with tmp.open('xb') as f:f.write(v)
        tmp.rename(dest)
    print(len(v),sha(dest))
