"""Two compact figures rendered from the signed HP and scatter tables."""
from domain11 import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import csv,io,math
OUT=HERE/'results'
ink='#132e46';muted='#4f6678';pale='#dce6ec';green='#006b6c';orange='#aa4528';blue='#355a9b'

@lru_cache(None)
def font(size,bold):
    path=Path(os.environ['SystemRoot'])/'Fonts'/('msyhbd.ttc' if bold else 'msyh.ttc')
    return ImageFont.truetype(str(path),size*2)
def values(name):
    with (OUT/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
class Canvas:
    def __init__(self,h):
        self.img=Image.new('RGB',(2240,2*h),'white')
        self.d=ImageDraw.Draw(self.img)
    def text(self,x,y,t,size=16,c=ink,b=False,align='lm'):
        self.d.text((round(2*x),round(2*y)),t,fill=c,font=font(size,b),anchor=align)
    def line(self,x,y,X,Y,c=pale,w=1):
        self.d.line((2*x,2*y,2*X,2*Y),fill=c,width=round(w*2))
    def dot(self,x,y,r,c):
        self.d.ellipse((2*x-2*r,2*y-2*r,2*x+2*r,2*y+2*r),fill=c)
    def band(self,y,h,c='#eef4f7'):
        self.d.rectangle((46,y*2,2194,(y+h)*2),fill=c)
    def render(self,name):
        b=io.BytesIO()
        self.img.save(b,'PNG')
        dst=OUT/(name+'.png')
        if dst.exists():assert dst.read_bytes()==b.getvalue()
        else:
            tmp=dst.with_suffix('.stage')
            with tmp.open('xb') as f:f.write(b.getvalue())
            tmp.rename(dst)
        print(name,len(b.getvalue()),sha(dst))
def effects():
    obs={(r['scope'],r['method'],r['control']):r for r in values('paired')}
    rows=[
       ('M8 对 X8','主检验','separate','M8','X8'),
       ('M8 对原动作','顺序二','separate','M8','history'),
       ('L8 对 M2','顺序三','separate','L8','M2'),
       ('M8 对 X8','精英','elite','M8','X8'),
       ('M8 对 X8','Boss','boss','M8','X8'),
       ('M8 对 X8','两敌共选','shared','M8','X8'),
       ('M8 对原动作','两敌共选','shared','M8','history'),
       ('L8 对 M8','四分之一成本','separate','L8','M8'),
       ('R8 对 M2','轮换拉丁方','separate','R8','M2'),
       ('L8 对 R8','固定对轮换','separate','L8','R8'),
       ('L8 对 M2','单次抽样','separate','L8_one','M2_one')]
    half=math.ceil(2*max(abs(float(obs[a,b,c][k])) for _,_,a,b,c in rows for k in ('lo','hi')))/2
    cv=Canvas(970);txt=cv.text
    txt(40,43,'平均 16 种搭配后选牌，能省多少战损？',28,ink,True)
    txt(1078,43,'REPLAY  11',18,green,True,'rm')
    n=obs['separate','M8','X8']['n']
    txt(40,87,f'{n} 个新世界   /   正常满血单战   /   正数表示前者损失更低，横线为按世界配对重抽的 95% 区间',16,muted)
    cv.band(121,42)
    txt(40,142,'比较',16,ink,True)
    txt(193,142,'范围',16,ink,True)
    txt(942,142,'平均节省 HP 及区间',16,ink,True,'mm')
    cv.band(165,169,'#edf8f6')
    def px(v):return 564+206*v/half
    for j in range(-2,3):
        v=j*half/2
        txt(px(v),142,f'{v:g}',14,muted,False,'mm')
        cv.line(px(v),165,px(v),796,pale if j else '#698394',1 if j else 1.5)
    for i,(label,detail,scope,a,b) in enumerate(rows):
        y=193+57*i
        r=obs[scope,a,b]
        c=green if i<3 else blue if i<=6 else orange
        txt(40,y,label,17,c,True)
        txt(193,y,detail,15,muted)
        v,l,h=(float(r[k]) for k in ('delta','lo','hi'))
        cv.line(px(l),y,px(h),y,c,2)
        for k in (l,h):cv.line(px(k),y-5,px(k),y+5,c,1.5)
        cv.dot(px(v),y,5.5,c)
        txt(885,y,f'{v:+.3f}',17,c,True,'rm')
        txt(912,y,f'[{l:+.3f}, {h:+.3f}]',15,muted)
        cv.line(24,y+28,1096,y+28,pale,2 if i in (2,6) else 1)
    txt(40,831,'M8 按动作的搭配均值选牌，X8 挑最低损失路径。两者每个敌人均使用 512 场发现战斗。',16,ink)
    txt(40,868,'每敌 128 场时，M2 覆盖 64 条路径的两个键，L8 固定 16 条测八键，R8 按键轮换路径。',16,ink)
    txt(40,906,'除单次抽样外，稀疏方案先按每个设计选牌，再平均独立战果。前三行按预定顺序判断，其他为探索。',15,muted)
    txt(40,938,'每题三组菜单全部可见，不能换算为自然跑局胜率。',15,muted)
    cv.render('effects')
def size():
    data=[r for r in values('scatter') if r['tier']=='all' and r['filter']=='all']
    summary={r['response']:r for r in values('slopes') if r['tier']=='all' and r['filter']=='all' and r['control']=='0'}
    acts=sorted(set(int(r['act']) for r in data))
    cv=Canvas(1144);txt=cv.text
    txt(40,44,'起始牌数与可复现的选牌差异',27,ink,True)
    txt(1078,43,'REPLAY  11',18,green,True,'rm')
    txt(40,87,'每点一个世界，先对两敌取均值。横坐标为首次领取前永久牌数，同牌数的点略微错开。',16,muted)
    span=1064/len(acts)
    for j,(k,name,unit) in enumerate([('cross_U','各动作平均效果的可复现变异','HP²'),
        ('cross_R','非加法残差的可复现变异','HP²'),('X_res','X8 相对 M8 的独立残差收益','HP')]):
        t=125+313*j
        row=summary[k]
        cv.band(t,41)
        txt(40,t+20,name+'  ('+unit+')',17,ink,True)
        slope=(f"每多 5 张   {float(row['slope']):+.2f}   [{float(row['lo']):+.2f}, {float(row['hi']):+.2f}]"
               if row['slope'] else '斜率不可估')
        txt(1076,t+20,slope,16,muted,True,'rm')
        yvals=[float(v[k]) for v in data]
        low=min(yvals+[0]);high=max(yvals+[0])
        pad=(high-low or 1)*.07
        l=low-pad;h=high+pad
        for i,act in enumerate(acts):
            subset=[r for r in data if int(r['act'])==act]
            c=(green,orange,blue)[i];x0=95+i*span;x1=span*(i+1)+5
            ns=sorted(set(int(r['n']) for r in subset))
            def xp(n):return x0+(n-ns[0]+.5)/(ns[-1]-ns[0]+1)*(x1-x0)
            def yp(v):return t+265-(v-l)/(h-l)*174
            txt(x0,t+68,f'第 {act} 幕   ·   {len(subset)} 个世界',16,c,True)
            for a in [low,(low+high)/2,high]:
                cv.line(x0,yp(a),x1,yp(a))
                txt(x0-10,yp(a),f'{a:.1f}',13,muted,False,'rm')
            cv.line(x0,yp(0),x1,yp(0),'#91a3b1',1.5)
            for n in ns:
                txt(xp(n),t+283,str(n),14,muted,False,'mm')
                z=[r for r in subset if int(r['n'])==n]
                for idx,v in enumerate(z):
                    cv.dot(xp(n)+min(9,(x1-x0)/(ns[-1]-ns[0]+1)/len(z))*(idx-(len(z)-1)/2),yp(float(v[k])),4,c)
    txt(40,1079,'斜率在各幕内分别中心化后合并。区间按幕分层、按整个世界重抽。负的变异估计保留。',15,muted)
    txt(40,1111,'第三行正值表示 X8 选中的组合在独立测量中保留了残差优势。观察性关系无法证明牌数的因果作用。',15,muted)
    cv.render('size')
if __name__=='__main__':
    gate(50000000,False)
    effects()
    size()
