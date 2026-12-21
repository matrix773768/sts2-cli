"""Dependency-free SVG charts, numeric labels next to observed rates."""
from core import *
from html import escape
ink='#132C39';muted='#49606B';teal='#006F67';violet='#7850A8';rust='#AC462B'
def rect(x,y,w,h,c,r=0):
 return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>'
def label(x,y,t,size=16,c=ink,anchor='start',weight=400):
 return f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(t))}</text>'
def pct(x):return f'{float(x)*100:.1f}%'
def start(h,t,d):
 return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 {h}" width="1080" height="{h}" font-family="Segoe UI,Microsoft YaHei,sans-serif">',rect(0,0,1080,h,'#F7F9F9'),label(38,43,t,25,ink,'start',700),label(38,73,d,15,muted)]
def write(k,s):
 out='\n'.join(s+['</svg>']);assert 'NaN'not in out
 import xml.etree.ElementTree as e
 e.fromstring(out)
 put('figures/'+k+'.svg',out+'\n')
def flow():
 z=readtab('transitions')
 s=start(590,'相同新世界中，哪些四答成功得以保留？','每臂 2,048 个祖先 × 7 个种子。每条横带合计 14,336 个组次。两次均有错指两时点都未四答全对。')
 cols=[teal,'#BE5539',violet,'#DDE6E8']
 for i,f in enumerate(['两次全对','L3 丢失','L3 新增','两次均有错']):
  x=45+225*i;s+=[rect(x,102,23,14,cols[i],2),label(x+32,115,f)]
 for j,a in enumerate(ARMS):
  q=next(r for r in z if (r['panel'],r['subset'],r['arm'],r['stage'])==('new','all',a,STAGES[1]))
  y=151+j*102;counts=[int(q[k])for k in ('kept','lost','gained','both_wrong')]
  assert sum(counts)==14336
  s+=[label(45,y+6,a,19,ink,'start',700),label(102,y+6,'L2 末 '+pct(int(q['base'])/14336)+'   →   L3 第 256 步 '+pct(q['rate'])),label(1030,y+6,'旧正确中保留 '+pct(q['retention']),16,muted,'end')]
  x=45
  for u,(n,c)in enumerate(zip(counts,cols)):
   w=n*985/14336
   s.append(rect(x,y+19,w,40,c))
   if w>=48:s.append(label(x+w/2,y+45,f'{n:,}',15,'white'if u<3 else ink,'middle',600))
   else:s.append(label(x+w/2,y+78,f'{n:,}',13,c,'middle',700))
   x+=w
 s.append(label(45,575,'四答率为同一组两对世界全部正确的比例。所有非法操作与超限均计为失败。',14,muted))
 write('paired',s)
def heat():
 data=readtab('confusion');s=start(915,'已给出正确属性列，下一步执行什么？','DV，标准前缀，原阈值。每行 512 个世界 × 7 个种子。颜色深度对应第一条自由指令所占比例。')
 for j,k in enumerate(['属性','要求','max','min','sum','ceil','clamp0','≤能量','dup','其他','最终答对']):
  s.append(label([66,155,241,330,419,508,597,686,775,864,984][j],115,k,15,muted,'middle',600))
 for i,st in enumerate(STAGES[:2]):
  y=150+354*i;s.append(label(36,y,['L2 末','L3 第 256 步'][i],18,ink,'start',700))
  for q,g in enumerate(GS):
   for r,b in enumerate(RED[:2]):
    a=next(v for v in data if (v['arm'],v['stage'],v['mode'],v['goal'],v['threshold'],v['target'])==('DV',st,'pre',str(g),'0',b))
    l=y+13+q*60+r*28
    s.extend([label(66,l+19,'g'+str(g),15,muted,'middle'),label(155,l+19,b,16,ink,'middle',600)])
    n=int(a['n']);numbers=[int(a[k])for k in ['max','min','sum','ceil','clamp0','<=energy','dup']]
    numbers+=[n-sum(numbers)]
    for c,h in enumerate(numbers):
     v=h/n;t=(0,108,99)if c==r else (175,68,41)
     color='#'+''.join(f'{round(x*v+240*(1-v)):02x}'for x in t)
     x=241+89*c;s.extend([rect(x-43,l,86,26,color,3),label(x,l+18,pct(v)if v else '·',14,'white'if v>.57 else ink,'middle')])
    s.append(label(984,l+18,pct(int(a['hits'])/n),15,ink,'middle',700))
 s+= [label(37,846,'绿色表示直接按要求归约，橙色表示其他操作。其他操作也可能得到正确答案。求和对照另见数据表。',15,muted),
 label(37,878,'g5 原始输出     g6 消耗格挡     g7 增益输出     g8 输出加格挡     g18 每段附加收益',15,ink)]
 write('reductions',s)
def progression():
 z=readtab('transitions');s=start(495,'六个冻结时点的四答全对率','新面板，同一批 2,048 组。横轴按快照排列，训练更新数的间距不同。')
 for y in range(5):
  b=393-68*y;s+=[rect(98,b,914,1,'#D4DFE1'),label(85,b+5,str(y*25)+'%',14,muted,'end')]
 for j,t in enumerate(['L2 末','L3 / 256','L3 / 512','L3 末','L4 末','L5 末']):s.append(label(100+181*j,430,t,15,ink,'middle'))
 for i,a in enumerate(ARMS):
  c=[teal,rust,violet,'#2B6393'][i];x=158+i*205;s.extend([rect(x,466,25,4,c),label(x+34,474,a,16,c,'start',600)])
  t=[next(float(r['rate'])for r in z if r['arm']==a and r['stage']==k and r['panel']=='new')for k in STAGES]
  pts=[(100+181*j,393-272*v)for j,v in enumerate(t)]
  s.append('<polyline fill="none" stroke="'+c+'" stroke-width="3" points="'+' '.join(f'{u:.2f},{b:.2f}'for u,b in pts)+'"/>')
  for u,b in pts:s.append(f'<circle cx="{u}" cy="{b:.2f}" fill="{c}" stroke="white" stroke-width="1" r="5"/>')
 write('trajectory',s)
if __name__=='__main__':
 with job('charts'):flow();heat();progression()
