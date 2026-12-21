from base5 import *
from html import escape
PALETTE=['#00685F','#50A391','#8540BD','#B784D3','#AF4E00','#E29447']
def label(x,y,s,fs=15,color='#223743',anchor='start',bold=False):
 return f'<text x="{x}" y="{y}" font-size="{fs}" fill="{color}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{escape(str(s))}</text>'
def line(x,y,u,v,c='#DCE5E8',w=1):
 return f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{c}" stroke-width="{w}"/>'
def chart(name,title,note,panels):
 h=116+len(panels)*285
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1030" height="{h}" viewBox="0 0 1030 {h}" font-family="Segoe UI, Microsoft YaHei, sans-serif">',f'<rect width="1030" height="{h}" fill="#FAFCFD"/>',label(40,39,title,24,bold=True),label(40,69,note,14)]
 for i,a in enumerate(ARMS):
  x=46+i*150;s.extend([line(x,96,x+27,96,PALETTE[i],4),label(x+35,101,a,16,bold=True)])
 for j,(heading,xs,vals,scale)in enumerate(panels):
  y=168+j*285;s.append(label(40,y-24,heading,17,bold=True))
  for r in [0,.25,.5,.75,1]:
   u=y+190*(1-r);s+= [line(100,u,982,u),label(88,u+5,f'{r*100:g}%'if scale==1 else f'{r*scale:.1f}',14,anchor='end')]
  for i,v in enumerate(xs):
   x=100+i*882/(len(xs)-1);s.append(label(x,y+216,v,14,anchor='middle'))
  for i,(arm,c)in enumerate(zip(ARMS,PALETTE)):
   if arm not in vals:continue
   pts=[(100+k*882/(len(xs)-1),y+190*(1-v/scale))for k,v in enumerate(vals[arm])]
   style='stroke-dasharray="6 4"'if arm[1]=='H'else ''
   s.append(f'<polyline points="{" ".join(f"{x:.2f},{u:.2f}"for x,u in pts)}" fill="none" stroke="{c}" stroke-width="2.7" {style}/>')
   s.extend(f'<circle cx="{x:.2f}" cy="{u:.2f}" r="{5.8-i*.7}" fill="{c}" stroke="white" stroke-width=".7"/>'for x,u in pts)
 put('figures/'+name+'.svg','\n'.join(s+['</svg>'])+'\n')
def plot():
 main=loadtab('main');z=loadtab('transfer');le=loadtab('learning');cur=loadtab('curve')
 assert all(len(read(OUT/'train'/a/'end.json')['stages'])==6 for a in ARMS)
 def vals(tab,key,ids,f,arms=ARMS[:4],keep=lambda r:True):
  return {a:[float(next(r[f]for r in tab if r['arm']==a and keep(r)and r[key]==str(k)))for k in ids]for a in arms}
 def m(f):
  return vals(main,'panel',['K'+str(b)for b in BUD],f)
 chart('budget','调用预算与成本','实线为可见冻结表示，虚线为黑箱。点重合时请对照表格。所有横坐标按预算档位等距排列。',[
  ('每组四个答案全部正确',BUD,m('all4'),1),('单个世界正确率，失败仍在分母',BUD,m('accuracy'),1),('每个世界实际付费调用量',BUD,m('calls'),max(1,math.ceil(max(max(v)for v in m('calls').values()))))])
 steps=[(str(l),str(u))for l in range(6)for u in (256,1024 if l<5 else 8192)]
 def points(f):
  return {a:[float(next(r[f]or 1 for r in le if r['arm']==a and (r['level'],r['step'])==t))for t in steps]for a in ARMS[:4]}
 names=[f'L{l} 初'if u=='256'else f'L{l} 末'for l,u in steps]
 chart('progress','从单体查询到条件期望','每级取 256 步和末点。旧级回测取已学各级中最低值，L0 暂无旧级，标在 100%。',[
  ('当前级自主开发准确率',names,points('dev'),1),('旧级中最低回测准确率',names,points('forget_min'),1)])
 ts=['ordinary','entity','relation','reverse','size','joint','native']
 c=vals(z,'panel',ts,'accuracy',ARMS,lambda r:int(r['budget'])==(0 if r['arm'][0]=='N'else 64))
 identity=[('0','0')]+[(str(l),'1024'if l<5 else '8192')for l in range(6)]
 def first(k):
  return {a:[float(next(r['first']for r in cur if r['panel']==k and r['arm']==a and r['budget']=='0'and (r['level'],r['step'])==t))for t in identity]for a in ARMS}
 ticks=['初始']+['L'+str(i)for i in range(6)]
 chart('transfer','迁移与首次判断','第一幅为各迁移面板的末点。其余为同一 128 道回溯题，动作执行前的直接判断，未追加直觉监督。',[
  ('单世界正确率，工具臂 K64，直接预测无工具',['常规','实体','新组合','新关系','规模','联合','原生'],c,1),
  ('可由向量识别的固定段数',ticks,first('identified'),1),('隐藏事实',ticks,first('hidden'),1),('分布变化',ticks,first('shift'),1)])
if __name__=='__main__':
 with job('figures'):plot()
