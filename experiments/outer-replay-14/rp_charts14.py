"""Publication figures drawn from numeric tables only."""
from base14 import *
OUT=RES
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

COLORS=[ORANGE,BLUE,'#8450A1',TEAL]
def trajectory():
    canvas(826)
    words(44,46,'训练阶段如何影响校准与选路',33,b=True)
    words(45,92,'95,968 条训练标签   /   每条曲线汇总三个初始化   /   虚线标记第 2,250 步，随后 B 和 D 开始衰减',18,MUTED)
    for i,title in enumerate(('A   固定学习率','B   衰减','C   固定学习率 + EMA','D   衰减 + EMA')):
        x=(51,342,593,953)[i]
        line(x,140,x+27,140,COLORS[i],4);words(x+38,140,title,18,COLORS[i],True)
    points=read(LOCK14)['points']
    dev=data('curve')
    perf={(r['panel'],r['model'],r['step']):r for r in data('metrics') if r['scope']=='all' and r['target']=='both'}
    for j,(key,caption,panel) in enumerate([
          ('dev','开发集  ·  四项 RMSE（HP）',None),
          ('mse','完整构筑  ·  去噪 MSE（HP²）','held'),
          ('local','三菜单  ·  同根相对 MSE（HP²）','transfer'),
          ('x','三菜单  ·  选中路径实测战损（HP）','transfer')]):
        x=35+604*(j%2)
        y=172+303*(j//2)
        values=[]
        for g in 'ABCD':
            if panel:
                series=[float(perf[panel,'full/'+g,str(t)][key]) for t in points]
            else:
                series=[math.sqrt(np.mean([float(r[key]) for r in dev if r['pool']=='full' and r['group']==g and int(r['step'])==t])) for t in points]
            values.append(series)
        yof=frame(x,y,caption,limits(np.ravel(values)))
        def xof(t):return x+74+488*t/4499
        for k in range(8):line(xof(2250),y+71+k*22,xof(2250),y+82+k*22,'#92A6B7',1)
        for t in points[::2]:words(xof(t),y+266,f'{t:,}',15,MUTED,False,'mm')
        for series,c in zip(values,COLORS):
            prev=None
            for t,v in zip(points,series):
                q=xof(t),yof(v)
                if prev:line(*prev,*q,c,3)
                dot(*q,c);prev=q
    words(45,789,'各图均为越低越好。前半程 A 与 B、C 与 D 重叠。右下图逐敌从 64 个终点中选择，历史结果只用于诊断。',17,MUTED)
    save('trajectory.png')

def effects():
    canvas(784)
    words(44,47,'同一批世界上的配对改善',33,b=True)
    words(45,92,'点为每世界平均差，线为按世界重抽的 95% 区间。正值有利于右侧方案。主比较为全量 A → D 的完整构筑误差。',18,MUTED)
    r={(v['panel'],v['left'],v['right']):v for v in data('comparisons')
       if v['step']=='4499' and v['scope']=='all' and v['target']=='both'}
    pairs=[('full/A','full/D','全量   A → D'),('full/A','full/B','全量   A → B'),('full/A','full/C','全量   A → C'),
           ('full/B','full/D','全量   B → D'),('full/C','full/D','全量   C → D'),('half/A','half/D','半量   A → D'),
           ('half/D','full/D','D   半量 → 全量'),('dense1401/D','wide1401/D','D   密 → 宽  1401'),('dense1402/D','wide1402/D','D   密 → 宽  1402')]
    for k,(_,_,label) in enumerate(pairs):
        yy=205+54*k
        if k==0:box(33,yy-26,1194,52,'#E8F4F0')
        if k in (5,7):line(35,yy-27,1225,yy-27)
        words(48,yy,label,17,TEAL if k==0 else INK,k==0)
    for j,(panel,key,title,unit) in enumerate([('held','mse','完整构筑误差下降','HP²  ·  117 个世界'),
       ('transfer','local','同根相对误差下降','HP²  ·  23 个世界'),('transfer','x','选路省血','HP  ·  23 个世界')]):
        left=240+j*336
        words(left,137,title,19,INK,True)
        words(left,162,unit,15,MUTED)
        cells=[[float(r[panel,a,b][key+t]) for t in ('','_lo','_hi')] for a,b,_ in pairs]
        bounds=limits([*np.ravel(cells),0])
        def xof(t):return left+232*(t-bounds[0])/(bounds[-1]-bounds[0])
        for u in bounds:
            line(xof(u),180,xof(u),664,'#7B8A95' if abs(u)<1e-10 else GRID)
            words(xof(u),685,format(round(u,4),'g'),14,MUTED,False,'mm')
        color=(TEAL,BLUE,ORANGE)[j]
        for k,(mean,lo,hi) in enumerate(cells):
            yy=205+54*k
            line(xof(lo),yy,xof(hi),yy,color,2)
            for u in (lo,hi):line(xof(u),yy-5,xof(u),yy+5,color,2)
            dot(xof(mean),yy,color)
            words(left+305,yy,f'{mean:+.2f}',17,color,True,'rm')
    words(44,739,'全量与半量分别有 95,968 和 47,984 条标签。宽、密两组均为半量。两套抽样复用了部分菜单和同一批评估世界。',17,MUTED)
    save('effects.png')
if __name__=='__main__':
    safe(False)
    trajectory()
    effects()
