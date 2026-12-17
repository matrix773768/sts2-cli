"""Publication figures drawn from numeric tables only."""
from base13 import *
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
    publish(OUT/name,file.getvalue())
def one():
    canvas(746)
    words(44,49,'完整构筑的期望战损误差',34,b=True)
    words(44,99,'RP12 单菜单  ·  163 个世界  /  288 个时点  /  四个行动等权  ·  跨折校正 RMSE，单位 HP，越低越好',21,MUTED)
    data={(r['model'],r['scope'],r['target']):float(r['rmse']) for r in rows(OUT/'absolute.csv') if r['sample']=='equal4' and r['rmse']}
    for k,(name,u,v) in enumerate([('一幕精英','Act1','elite'),('一幕 Boss','Act1','boss'),('二幕精英','Act2','elite'),('二幕 Boss','Act2','boss'),('总体','all','both')]):
        x=245+195*k
        words(x+91,158,name,21,INK,True,'mm')
        for i,arm in enumerate(ARMS):
            y=190+58*i
            q=data[arm,u,v]
            if not k:words(44,y+25,['V7','Mix-Card','Natural-Card','Mix-Abs','Mix-K4','纯资源','满血上限'][i],21,INK,i<5)
            c=tuple(round(a+(b-a)*min(q/18,1)) for a,b in zip((238,248,247),(27,85,126)))
            box(x,y,182,51,c)
            words(x+91,y+25,f'{q:.2f}',22,'white' if q>9.5 else INK,True,'mm')
    line(44,610,1214,610)
    words(44,650,'第二幕 Boss 死亡率 91.6%。只预测损失等于满血上限，RMSE 也仅有 4.67 HP。',23,ORANGE,True)
    words(44,698,'深色表示误差大，18 HP 以上用相同深色。总体按世界等权，先汇总平方误差再开方。',20,MUTED)
    save('strength.png')
def tree():
    canvas(793)
    words(42,48,'同根三菜单   /   排序与选中终点的收益',33,b=True)
    words(42,97,'RP12  ·  16 个世界  /  每根两名敌人  /  每题 64 条路径  ·  圆点为均值，线段为世界配对重抽 95% 区间',20,MUTED)
    def data(name):
        return {(v['model'],v['bucket']):v for v in rows(OUT/(name+'.csv')) if v['panel']=='12' and v['scope']=='all' and v['target']=='both'}
    dist=data('distance');act=data('methods')
    words(42,162,'按真实卡牌编辑数分组的排序一致率',24,INK,True)
    words(663,162,'相对均匀随机路径节省的 HP',24,INK,True)
    for left,defs,col,db in [(42,['edit1','edit2','edit3'],'rank',dist),(663,['M','X','G'],'uniform_hp',act)]:
        values=[db[a,k] for a in ARMS[:5] for k in defs]
        l=min(float(v[col+'_lo']) for v in values);r=max(float(v[col+'_hi']) for v in values)
        step=.05 if left==42 else 2
        ref=.5 if left==42 else 0
        lo=np.floor(min(l,ref)/step)*step;hi=np.ceil(max(r,ref)/step)*step
        def pos(x):return left+162+385*(x-lo)/(hi-lo)
        for q in np.arange(lo,hi+.001,step):
            x=pos(q);line(x,242,x,635,MUTED if abs(q-ref)<1e-6 else GRID)
            words(x,661,format(q,'.0%') if left==42 else f'{q:.0f}',16,MUTED,False,'mm')
        for k,(m,c) in enumerate(zip(defs,[TEAL,BLUE,ORANGE])):
            x=left+k*174;dot(x+7,209,c)
            words(x+20,209,[str(k+1)+' 张',('M 边际','X 枚举','G 贪心')[k]][int(left!=42)],18,c,True)
        for i,a in enumerate(ARMS[:5]):
            y=276+79*i
            words(left,y,a,19,INK,True)
            for j,(k,c) in enumerate(zip(defs,[TEAL,BLUE,ORANGE])):
                row=db[a,k];mid=pos(float(row[col]))
                loc=y+(j-1)*19
                line(pos(float(row[col+'_lo'])),loc,pos(float(row[col+'_hi'])),loc,c,2)
                dot(mid,loc,c)
    line(630,148,630,687)
    words(42,720,'编辑一步可增加、删除或替换一张永久牌。排序平局计半。每种方法分别按敌人和初始化行动。',19,MUTED)
    words(42,759,'同一模型换方法的差值须用配对区间判断。右图各点均以随机路径为参照。',19,MUTED)
    save('descendants.png')
if __name__=='__main__':
    if '--tree' in sys.argv:tree()
    else:one()
