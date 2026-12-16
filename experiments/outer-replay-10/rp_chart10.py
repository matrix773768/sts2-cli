"""Render paired effects entirely from the archived tables, without any model or game runtime."""
from domain10 import *
import csv,math,io
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont

OUT=HERE/'results'
def values(name):
    with (OUT/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
def collect():
    rows=values('paired.csv')
    ix={(r['arm'],r['method'],r['control']):r for r in rows
        if r['scope']=='all' and r['run']=='mean' and r['test']=='both'}
    data=[
        ('M999-N 三步比一步',ix['M999-N','D3','D1']),
        ('M999-N 两步比一步',ix['M999-N','D2','D1']),
        ('V7 三步比一步',ix['V7','D3','D1']),
        ('M999-P 三步比一步',ix['M999-P','D3','D1']),
        ('实测穷举比实测贪心',ix['measured','X','G']),
        ('实测穷举比 M999-N 三步',ix['M999-N','X','D3']),
        ('M999-N 三步比原选牌',ix['M999-N','D3','history'])]
    doses=sorted([r for r in values('dose_summary.csv') if r['scope']=='all' and r['test']=='both'],
                 key=lambda r:int(r['k']))
    return data,doses

@lru_cache(None)
def font(pt,bold):
    path=Path(os.environ['SystemRoot'])/'Fonts'/('msyhbd.ttc' if bold else 'msyh.ttc')
    return ImageFont.truetype(str(path),pt*2)
def render():
    data,doses=collect()
    bg='#ffffff';ink='#102d44';muted='#496478';line='#dde6ed';cols=['#006a77','#a44920']
    half=math.ceil(max(abs(float(r[k])) for _,r in data for k in ('lo','hi'))*4)/4
    img=Image.new('RGB',(2160,2032),bg)
    d=ImageDraw.Draw(img)
    def text(x,y,s,size=16,color=ink,b=False,anchor='lm'):
        d.text((int(2*x),int(2*y)),s,fill=color,font=font(size,b),anchor=anchor)
    def stroke(x,y,X,Y,c,w=1):d.line((2*x,2*y,2*X,2*Y),fill=c,width=round(w*2))
    def box(x,y,X,Y,c):d.rectangle((2*x,2*y,2*X,2*Y),fill=c)
    def point(x,y,r,c):
        d.ellipse((2*x-2*r,2*y-2*r,2*x+2*r,2*y+2*r),fill=c)
    text(40,44,'三次奖励，提前看完再选能节省多少战损？',28,ink,True)
    text(40,88,f'正常满血单战   /   {data[0][1]["worlds"]} 个世界，{data[0][1]["questions"]} 道逐敌题   /   横线为按世界配对重抽的 95% 区间',16,muted)
    text(1039,43,'REPLAY  10',18,cols[0],True,'rm')
    box(23,122,1057,168,'#edf3f6')
    text(40,145,'固定三组奖励',16,ink,True)
    text(920,145,'平均节省 HP 及区间',15,ink,True,'mm')
    def axis(v):return 526+v*237/half
    box(23,172,1057,226,'#e6f5f3')
    for j in range(-2,3):
        v=half*j/2
        text(axis(v),145,f'{v:g}',14,muted,False,'mm')
        stroke(axis(v),169,axis(v),555,line if j else '#7c93a5',1 if j else 1.5)
    for i,(label,r) in enumerate(data):
        y=199+54*i
        c=cols[int(i in (4,5))]
        text(40,y,label,16,c if i in (0,4) else ink,True)
        mid,lo,hi=(float(r[k]) for k in ('delta','lo','hi'))
        stroke(axis(lo),y,axis(hi),y,c,2)
        for v in (lo,hi):stroke(axis(v),y-5,axis(v),y+5,c,1.5)
        point(axis(mid),y,6,c)
        text(863,y,f'{mid:+.3f}',16,c,True,'rm')
        text(882,y,f'[{lo:+.2f}, {hi:+.2f}]',16,muted)
        if i<6:stroke(23,y+27,1057,y+27,line)
    text(40,585,'正值表示前者战损更低。模型按三个训练种子分别选择。实测策略用每个候选 8 场选择，在另一折检验。',15,muted)
    stroke(23,614,1057,614,line)
    text(40,657,'实测穷举相对实测贪心',22,ink,True)
    text(40,694,'每个候选用 K 场发现，固定用另一折 8 场验收，再交换两折。',16,muted)
    for x,c,t in [(692,cols[1],'发现时'),(838,cols[0],'独立验收')]:
        point(x,657,5,c);text(x+14,657,t,16,c,True)
    a=min([float(r['delta']) for r in doses]+[0])
    b=max([float(r['discovery_gain']) for r in doses]+[float(r['delta']) for r in doses]+[0])
    def loc(v):return 198+(v-a)*524/(b-a or 1)
    box(23,719,1057,758,'#edf3f6')
    text(40,738,'发现剂量',15,ink,True)
    text(460,738,'平均节省 HP',15,ink,True,'mm')
    text(851,738,'两折选中同一条路径的比例',15,ink,True,'mm')
    stroke(loc(0),760,loc(0),949,'#7c93a5',1.5)
    for i,r in enumerate(doses):
        y=781+46*i
        text(40,y,'K = '+r['k'],16,ink,True)
        d0,held=float(r['discovery_gain']),float(r['delta'])
        left,right=sorted([loc(d0),loc(held)])
        stroke(left,y,right,y,'#b4c7d2',2)
        for j,v in enumerate((held,d0)):
            first=(held<=d0)==(j==0)
            point(loc(v),y,5,cols[j])
            text(loc(v)+(-10 if first else 10),y,f'{v:+.2f}',15,cols[j],True,'rm' if first else 'lm')
        text(851,y,f'{float(r["same"]):.1%}',17,ink,True,'mm')
    stroke(23,950,1057,950,line)
    text(40,981,'四档剂量复用原表前缀。每题只优化一个指定敌人，结果不能换算为完整跑局通过率。',15,muted)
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
