"""Publication figures drawn from numeric tables only."""
from extra13 import extend,NOTE
extend()
from lab13b import *
from rp_table12 import publish
from functools import lru_cache
import csv,io,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageColor
INK='#152C42'; TEAL='#007264'; BLUE='#225DA4'; ORANGE='#AD4A16'; MUTED='#4F6375'; GRID='#DCE7EB'
@lru_cache(None)
def face(size,bold):
    return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/('msyhbd.ttc' if bold else 'msyh.ttc')),size*2)
def canvas(height):
    global im,d
    im=Image.new('RGB',(2520,height*2),'white');d=ImageDraw.Draw(im)
def words(x,y,val,size=20,c=INK,b=False,a='lm'):
    d.text((x*2,y*2),val,font=face(size,b),fill=c,anchor=a)
def box(x,y,w,h,c):
    d.rectangle((x*2,y*2,(x+w)*2,(y+h)*2),fill=c)
def line(x,y,u,v,c=GRID,w=1):
    d.line((x*2,y*2,u*2,v*2),c,w*2)
def dot(x,y,c):
    d.ellipse(((x-5)*2,(y-5)*2,(x+5)*2,(y+5)*2),fill=c)
def save(name):
    file=io.BytesIO()
    im.resize((im.width//2,im.height//2),Image.Resampling.LANCZOS).save(file,format='PNG')
    publish(name,file.getvalue())
def data(name):
    with (OUT/(name+'.csv')).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))

def limits(vals):
    vmin,vmax=min(vals),max(vals)
    rough=max(vmax-vmin,.05)/3
    unit=10**math.floor(math.log10(rough))
    step=next(x*unit for x in [1,1.5,2,2.5,3,4,5,6,8,10] if x*unit>=rough)
    low=math.floor(vmin/step-.09)*step
    high=math.ceil(vmax/step+.09)*step
    return np.linspace(low,high,1+round((high-low)/step))

def frame(x,y,title,levels):
    words(x,y+17,title,21,b=True)
    lo=levels[0];hi=levels[-1]
    def yof(v):return y+245-174*(v-lo)/(hi-lo)
    for t in levels:
        yy=yof(t)
        words(x+64,yy,format(round(t,4),'g'),15,MUTED,False,'rm')
        line(x+74,yy,x+562,yy,INK if abs(t)<1e-8 else GRID)
    return yof

def scale():
    stats=read(OUT/'summary.json')
    n=stats['held']['worlds'];m=stats['transfer']['worlds']
    canvas(838)
    words(44,49,'扩大训练样本后，评价器的表现怎样变化？',33,b=True)
    words(44,99,f'每个规模 3 个初始化，各更新 4,499 次。横轴为不同训练标签数。绝对误差有 {n} 个世界，同根比较有 {m} 个世界。',19,MUTED)
    for idx,(name,key,caption,mult,color) in enumerate([
          ('absolute','rmse','完整构筑 RMSE  ·  HP，越低越好',1,BLUE),
          ('tree','local','同根相对 MSE  ·  HP²，越低越好',1,BLUE),
          ('tree','rank','64 路两两排序准确率  ·  %，越高越好',100,TEAL),
          ('tree','x_save','全枚举 X 相对均匀路径节省的 HP，越高越好',1,TEAL)]):
        x=44+idx%2*608;y=137+idx//2*317
        rows={r['model']:r for r in data(name) if r['scope']=='all' and r['target']=='both'}
        levels=stats['labels']
        v=[float(rows[str(k)][key])*mult for k in levels]
        yc=frame(x,y,caption,limits(v))
        last=None
        for j,(size,t) in enumerate(zip(levels,v)):
            xx=x+119+j*132
            yy=yc(t)
            if last:line(*last,xx,yy,color,3)
            last=xx,yy
            dot(xx,yy,color)
            words(xx,yy-20,f'{t:.2f}',17,color,True,'mm')
            words(xx,y+269,f'{size:,}',16,MUTED,False,'mm')
    line(44,765,1216,765)
    words(44,797,'点为世界等权均值或其平方根。四幅图的纵轴各自缩放，预登记的增量与配对区间见正文。',18,MUTED)
    save('scale.png')

def updates():
    canvas(550)
    words(44,49,'固定更新次数下的训练与开发误差',33,b=True)
    words(44,99,'每点先在三个初始化间平均 MSE，再开平方。训练取前 1,024 题的 K1，开发取固定 400 题的四键均值。',19,MUTED)
    rows=data('curves')
    sizes=read(OUT/'summary.json')['labels']
    colors=[MUTED,ORANGE,TEAL,BLUE]
    for j,(k,c) in enumerate(zip(sizes,colors)):
        x=50+228*j
        line(x,148,x+35,148,c,3);dot(x+17,148,c)
        words(x+46,148,f'{k:,} 条',18,c,True)
    for j,(name,caption) in enumerate([('train_mse','训练 RMSE  ·  HP'),('dev_mse','开发 RMSE  ·  HP')]):
        x=44+j*608;y=183
        pts={}
        for size in sizes:
            pts[size]=[]
            for step in sorted({int(r['step']) for r in rows if r['regular']=='True'}):
                vals=[float(r[name]) for r in rows if int(r['step'])==step and int(r['labels'])==size]
                assert len(vals)==3
                pts[size].append((step,math.sqrt(np.mean(vals))))
        cy=frame(x,y,caption,limits([v for points in pts.values() for _,v in points]))
        for k,c in zip(sizes,colors):
            last=None
            for step,v in pts[k]:
                xx=x+74+486*step/4499;yy=cy(v)
                if last:line(*last,xx,yy,c,2)
                last=xx,yy
                dot(xx,yy,c)
        for step,_ in pts[k][::2]:
            words(x+74+486*step/4499,y+269,f'{step:,}',16,MUTED,False,'mm')
    line(44,485,1216,485)
    words(44,515,'横轴为优化器更新步数。两图纵轴各自缩放。所有正式评价只用末步权重，额外第六遍读数另表报告。',18,MUTED)
    save('updates.png')
if __name__=='__main__':
    scale()
    updates()
