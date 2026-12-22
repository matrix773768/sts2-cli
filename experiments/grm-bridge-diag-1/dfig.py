"""Deterministic report figures from the sealed score tables."""
from db import *
from html import escape
def base(w,h):
 return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">','<rect width="100%" height="100%" fill="#fcfbf7"/>','<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" fill="#162d3b">']
def label(x,y,t,size=16,anchor='start',fill='#162d3b',weight='400'):
 return f'<text x="{x}" y="{y}" font-weight="{weight}" fill="{fill}" font-size="{size}" text-anchor="{anchor}">{escape(str(t))}</text>'
def line(x,y,x2,y2,col='#dadee0',w=1):
 return f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
def dot(x,y,col,w=5):return f'<circle cx="{x}" cy="{y}" r="{w}" fill="{col}"/>'
def save(name,e):put(X/(name+'.svg'),'\n'.join([*e,'</g></svg>']))
def pairing():
 vals={ (r['reference'],r['alternative']):r for r in readtab('paired_scores')if r['endpoint']=='net'}
 sets=[('加入八项人工基础量','X','X+H0_8'),('原自动库换为逐次选择','X+O_8','X+S_8'),('只修正候选评分','X+O_8','X+F_8'),('再去除近重复','X+F_8','X+R_8'),('去重后逐次选择','X+R_8','X+S_8'),('加入战损与成长监督','X+Sstar_8','X+T_8'),('人工库增加扩展操作','X+H0_8','X+Hplus_14'),('原始特征加逐次选择','X','X+S_8')]
 h=656;q=base(1140,h);q.extend([label(36,49,'独立菜单的配对净损差值误差',28,weight='700'),label(36,82,'横轴为原组 MAE 减新组 MAE，单位 HP。向右表示误差降低。',18,fill='#4c6269')])
 cap=max(abs(float(vals[a,b][k])) for _,a,b in sets for k in ('low975','high975'))*1.08
 cap=math.ceil(cap*100)/100
 fx=lambda x:555+260*x/cap
 for i in [-1,-.5,0,.5,1]:
  x=fx(i*cap);q+=[line(x,126,x,574,'#536974' if i==0 else '#d8dedc',2 if i==0 else 1),label(x,116,('0'if i==0 else f'{cap*i:+.3f}'),14,'middle')]
 q.append(label(1110,116,'配对差  [区间]',15,'end'))
 for i,(title,a,b)in enumerate(sets):
  t=vals[a,b];y=153+i*55;key='975'if i<2 else '95';lo=float(t['low'+key]);hi=float(t['high'+key]);z=float(t['improvement']);col='#0a7365'if i<2 else '#4c6784'
  q.extend([label(36,y+6,title,17,fill=col,weight='700'if i<2 else '400'),line(fx(lo),y,fx(hi),y,col,3),dot(fx(z),y,col,6),label(1110,y+5,f'{z:+.4f}  [{lo:+.4f}, {hi:+.4f}]',16,'end',col)])
  if i==1:q.append(line(34,y+27,1110,y+27,'#aebdb9'))
 q.append(label(36,619,'前两项为预登记主比较，采用逐项 97.5% 区间。其余为探索性 95% 区间。均按世界配对自举。',16,fill='#4c6269'))
 save('paired',q)
def train():
 rows=readtab('epochs-paired');e=base(1120,473)
 e.extend([label(36,46,'相同程序和数据下，训练与开发走势分离',27,weight='700'),label(36,79,'五个配对种子先集成。纵轴为分支胜负 Brier，越低越好。圈出拟合区内部验证选定的轮次。',17,fill='#4c6269')])
 for i,(role,title,lo,hi)in enumerate([('training','训练',.1,.22),('development','开发',.205,.235)]):
  left=98+540*i;right=left+419;fy=lambda z:385-240*(z-lo)/(hi-lo)
  e.append(label(left,120,title,19,weight='700'))
  for k in range(4):
   val=lo+k*(hi-lo)/3;y=fy(val);e.extend([line(left,y,right,y),label(left-10,y+5,f'{val:.3f}',14,'end')])
  for j,a in enumerate(['X','M']):
   items=[z for z in rows if z['arm']==a and z['split']==role];col=['#486991','#b45424'][j]
   xx=left+173+j*128;e.extend([line(xx,113,xx+25,113,col,3),label(xx+33,118,['原始 X','混合 M'][j],15)])
   prev=None
   for k,r in enumerate(items):
    ep=int(r['epoch']);x=left+k*(right-left)/4;y=fy(float(r['brier']))
    if j==0:e.append(label(x,416,f'{ep} 轮',14,'middle'))
    if prev:e.append(line(*prev,x,y,col,3))
    if ep==lock('early')['epochs'][a]:e.extend([dot(x,y,col,10),dot(x,y,'#fcfbf7',8)])
    e.append(dot(x,y,col));prev=(x,y)
 e.append(label(36,454,'两图纵轴范围不同，横轴按保存的检查点依次排列。',14,fill='#4c6269'));save('learning',e)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='train':train()
  else:pairing()
