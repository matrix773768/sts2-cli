"""Rebuild the two fixed data figures from published CSVs. Offline, Python + Pillow and Chinese fonts."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import os,re,csv,sys,statistics,io
X=Path(__file__).resolve().parent
base=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
NAMES=['Flat','Bind','Bind96']
ink='#182d37';muted='#485f67';teal='#006757';line='#ccd9dd';soft='#f6f9f9'
@lru_cache(None)
def font(size,b):
    name=os.environ.get('RESEARCH_BOLD'if b else 'RESEARCH_FONT')or str(base/('msyhbd.ttc'if b else'msyh.ttc'))
    return ImageFont.truetype(name,size)
def read(name):
    with (X/'tables'/('exam-'+name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def average(nums):return statistics.mean(float(x) for x in nums)
def shade(rate):
    assert -.001<=rate<=100.001
    v=rate/100
    low=(244,248,247);mid=(146,201,190);high=(0,94,82)
    a,b=(low,mid)if v<.6 else(mid,high)
    k=v/.6 if v<.6 else(v-.6)/.4
    return tuple(round(x*(1-k)+y*k)for x,y in zip(a,b))
class Page:
    def __init__(self,w,h):
        self.img=Image.new('RGB',(w,h),'white')
        self.p=ImageDraw.Draw(self.img)
        self.w=w;self.h=h
    def txt(self,x,y,s,n=22,color=ink,strong=False,pos='lm',limit=None):
        f=font(n,strong);s=str(s)
        a,b,c,d=self.p.textbbox((x,y),s,anchor=pos,font=f)
        assert 0<=a<c<=self.w and 0<=b<d<=self.h,(x,y,s,(a,b,c,d))
        assert limit==None or c-a<=limit,(s,c-a,limit)
        self.p.text((x,y),s,fill=color,font=f,anchor=pos)
    def cell(self,x,y,w,h,v,n=22):
        self.p.rounded_rectangle((x+2,y+2,x+w-2,y+h-2),4,fill=shade(v))
        self.txt(x+w/2,y+h/2,('100'if v>=99.9999 else '0' if v==0 else f'{v:.1f}'),n,'white'if v>=77 else ink,True,'mm',w-4)
    def head(self,tag,title,note):
        self.txt(40,37,'GRM   /   01     +     '+tag,20,teal,True)
        self.txt(40,96,title,40,ink,True,limit=self.w-80)
        self.txt(40,152,note,23,muted,limit=self.w-80)
        self.p.line((40,192,self.w-40,192),fill=line,width=2)
    def save(self,k,write):
        b=io.BytesIO();self.img.save(b,'PNG',optimize=True)
        file=X/k
        if write:
            assert not (X/'SEAL.json').exists()
            if not file.exists():file.write_bytes(b.getvalue())
            else:assert file.read_bytes()==b.getvalue()
        else:
            with Image.open(file)as v:assert self.img.tobytes()==v.tobytes()
        print(k,self.w,self.h,len(b.getvalue()))
def learning(write):
    u=Page(1456,1036)
    u.head('独立验收','学完新课后，怎样使用以前学到的程序','七组配对均值，单位为 %。上图按训练阶段读出，下图每档从末课同一冻结点重新开始。')
    rows=read('by-seed')
    def head(y,caption,cols,space):
        u.txt(40,y,caption,26,ink,True,limit=310)
        for j,name in enumerate(cols):u.txt(360+j*space+space/2,y,name,23,muted,True,'mm',space-10)
    head(242,'未练组合的正确率',['首课末','二课 1/16','二课末','三课 1/16','三课末'],211)
    for i,a in enumerate(NAMES):
        y=280+68*i;u.txt(44,y+33,a,26,ink,True)
        for j,s in enumerate([2048,2304,6144,6528,12288]):
            v=[r['core']for r in rows if r['arm']==a.lower()and int(r['step'])==s]
            assert len(v)==7
            u.cell(360+211*j,y,211,67,average(v),27)
    u.txt(42,519,'同一批 10,560 个世界。归纳法随课重新拟合示范前缀，训练步数只适用于神经模型。',22,muted,limit=1360)
    u.p.line((40,564,1416,564),fill=line,width=2)
    head(613,'每个新词的示范数',['0','1','4','16','64','256'],176)
    rows=read('dose')
    for i,(label,a,field)in enumerate([('Flat   新词五类','flat','overall'),('Flat   旧组合','flat','old'),('Bind   新词五类','bind','overall'),('Bind   旧组合','bind','old')]):
        y=650+i*65+(12 if i>=2 else 0)
        u.txt(42,y+32,label,24,ink,True,limit=310)
        for j,n in enumerate([0,1,4,16,64,256]):
            v,=[float(r[field])for r in rows if r['arm']==a and int(r['n'])==n and r['step']=='12288']
            u.cell(360+176*j,y,176,65,v,26)
    u.txt(42,978,'新词共 6 个，每词另考 640 个新根。每份示范包含完整操作。旧组合固定复查 80 个首课留出根。',22,muted,limit=1360)
    u.save('learning.png',write)
def matrix(write):
    u=Page(1660,1760)
    u.head('末课零样本','66 个留出结构中，哪些组合最难','每格 160 个新世界，七组配对正确率（%）。每一列越深越准。首课 20 格，后两课 46 格，组内按 Flat 得分升序。')
    x=read('paired')
    vals={}
    for r in x:
        k=r['structure']
        assert int(r['n'])==1120
        z=vals.setdefault(k,{'flat':int(r['pre'])/11.2})
        assert z['flat']==int(r['pre'])/11.2
        z[r['arm']]=int(r['post'])/11.2
    order=sorted(vals,key=lambda k:(k[0],vals[k]['flat'],k))
    assert len(order)==66
    for x0 in [40,856]:
        u.txt(x0,238,'阶段   /   留出键',24,muted,True)
        for ix,a in enumerate(NAMES):u.txt(x0+427+57+ix*113,238,a,22,ink,True,'mm')
    for i,k in enumerate(order):
        x0,y=40+816*(i//33),269+41*(i%33)
        g,t=k.split('|')
        if i%2==0:u.p.rectangle((x0,y,x0+764,y+40),fill=soft)
        u.txt(x0+6,y+21,'首课' if g=='early'else '后续',21,teal if g=='early'else muted,True)
        u.txt(x0+88,y+21,t,21,ink,False,'lm',337)
        for j,name in enumerate(NAMES):u.cell(x0+427+113*j,y,113,41,vals[k][name.lower()],20)
    u.p.line((40,1642,1616,1642),fill=line,width=2)
    u.txt(40,1681,'attr  属性与归约      bind  属性搭配      reduce  关系与归约      guard  关系与约束      pack  打包约束      cover  需求与域',22,muted,limit=1570)
    u.txt(40,1724,'two- 表示同一题面有两类留出缺口。数值显示至多一位小数，整数分母与逐种子明细见 exam-cells.csv。',22,muted,limit=1570)
    u.save('structures.png',write)
if __name__=='__main__':
    assert sys.argv[1]in ('write','check')
    learning(sys.argv[1]=='write');matrix(sys.argv[1]=='write')
