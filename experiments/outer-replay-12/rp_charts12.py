"""Render measured estimates and learning curves from the public numeric tables."""
from domain12 import *
from rp_table12 import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
NAVY='#152F42'
BLUE='#2363AA'
TEAL='#007769'
ORANGE='#C05914'
PLUM='#785099'
MUTED='#456076'
GRID='#D9E3E9'
BG='#F6F9FB'
COLORS={'Mix-Card':TEAL,'Natural-Card':BLUE,'Mix-Abs':ORANGE,'Mix-K4':PLUM}
@lru_cache(None)
def face(size,bold):
    file='msyhbd.ttc' if bold else 'msyh.ttc'
    return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/file),size*2)
def readrows(name):
    with (RES/name).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
class Chart:
    def __init__(self,w,h):
        self.size=w,h
        self.im=Image.new('RGB',(w*2,h*2),'white')
        self.draw=ImageDraw.Draw(self.im)
    def text(self,x,y,s,size=21,color=NAVY,bold=False,anchor='lm'):
        self.draw.text((x*2,y*2),s,font=face(size,bold),fill=color,anchor=anchor)
    def line(self,pts,color=GRID,width=1):
        self.draw.line([(x*2,y*2) for x,y in pts],color,round(2*width),joint='curve')
    def point(self,x,y,color,r=4):
        self.draw.ellipse(((x-r)*2,(y-r)*2,(x+r)*2,(y+r)*2),fill=color)
    def save(self,name):
        f=io.BytesIO()
        self.im.resize(self.size,Image.Resampling.LANCZOS).save(f,'PNG')
        publish(name,f.getvalue())
def forest():
    rows=readrows('effects.csv')
    series=['V7','Natural-Card','Mix-Abs','Mix-K4','history']
    labels=['冻结基线 V7','仅自然来源','仅绝对损失','四键均值','历史选择']
    items=[next(r for r in rows if r['candidate']=='Mix-Card' and r['control']==name) for name in series]
    c=Chart(1420,658)
    c.text(58,56,'Mix-Card 在同一菜单上省了多少 HP？',35,NAVY,True)
    c.text(59,117,f"独立自然世界 {items[0]['n']} 个    /    完整菜单 {items[0]['questions']} 个    /    两敌等权    /    世界配对 95% 区间",22,MUTED)
    c.text(60,186,'对照',20,MUTED)
    c.text(642,186,'对照损失减去 Mix-Card 损失',20,MUTED,False,'mm')
    c.text(1180,186,'省 HP   [95% 区间]',20,MUTED,False,'mm')
    c.line([(56,212),(1360,212)])
    a,b=320,980
    span=max(abs(float(v[k])) for v in items for k in ('low','high'))
    dx=next(f for f in [.05,.1,.2,.25,.3,.4,.5,.6,.75,1.,1.25,1.5,2.,2.5,3.,5.,10.,20.] if f*3>=span)
    def x(v):return (a+b)/2+v*(b-a)/(6*dx)
    for j in range(-3,4):
        pos=x(j*dx)
        c.line([(pos,214),(pos,532)],MUTED if not j else GRID,2 if j==0 else 1)
        c.text(pos,555,f'{j*dx:g}',18,MUTED,False,'mm')
    for i,row in enumerate(items):
        y=245+i*64
        col=TEAL if i==0 else BLUE
        c.text(60,y,labels[i],23,NAVY,i==0)
        l,m,h=[float(row[k]) for k in ('low','hp','high')]
        c.line([(x(l),y),(x(h),y)],col,4)
        for u in (l,h):c.line([(x(u),y-7),(x(u),y+7)],col,2)
        c.point(x(m),y,col,9)
        c.text(1025,y,f'{m:+.3f}   [{l:+.3f}, {h:+.3f}]',21,col,i==0)
    c.text(59,612,'向右表示 Mix-Card 的平均净战损更低。第一行为唯一主检验，其余均为次要估计。',20,MUTED)
    c.save('effects.png')
def learning():
    rows=readrows('curves.csv')
    by=defaultdict(list)
    for r in rows:by[r['arm'],int(r['step'])].append(r)
    xs=sorted({k[1] for k in by})
    c=Chart(1520,980)
    c.text(64,55,'从 V7 开始微调的四组训练曲线',35,NAVY,True)
    c.text(64,112,'三次初始化等权平均    /    开发集四键均值    /    训练诊断每臂固定 1,024 题',21,MUTED)
    for j,(arm,col) in enumerate(COLORS.items()):
        x=70+j*366
        c.line([(x,169),(x+40,169)],col,5)
        c.text(x+53,169,arm,23,col,True)
    for i,(field,label) in enumerate([('dev_cost','开发集所选战损 · HP'),('dev_rank','开发集三牌排序 · %'),
                                      ('subset_rank','训练子集三牌排序 · %'),('dev_switch','开发集相对 V7 改选 · %')]):
        a=127+742*(i%2);top=278+352*(i//2);b=a+582
        c.text(a-62,top-46,label,23,NAVY,True)
        line={name:[np.mean([float(q[field]) for q in by[name,s]])*(1 if i==0 else 100) for s in xs] for name in COLORS}
        arr=np.array(list(line.values()))
        delta=max(.001,float(np.ptp(arr)))
        low=float(arr.min())-.06*delta;high=float(arr.max())+.06*delta
        if i==3:low=0.
        y=lambda z:top+216*(high-z)/(high-low)
        x=lambda s:a+(b-a)*s/xs[-1]
        for z in np.linspace(low,high,5):
            c.line([(a,y(z)),(b,y(z))])
            c.text(a-16,y(z),f'{z:.2f}' if i==0 else f'{z:.1f}',17,MUTED,False,'rm')
        for s in xs[::2]:c.text(x(s),top+242,str(s),17,MUTED,False,'mm')
        for name,vals in line.items():
            pts=[(x(s),y(v)) for s,v in zip(xs,vals)]
            c.line(pts,COLORS[name],3)
            for px,py in pts:c.point(px,py,COLORS[name],4.2)
    c.text(65,931,'横轴为参数更新次数。各次初始化按开发战损单独选点。训练子集标签密度及遍历次数不同，仅供学习诊断。',20,MUTED)
    c.save('learning.png')
if __name__=='__main__':
    gate(0,False)
    forest()
    learning()
