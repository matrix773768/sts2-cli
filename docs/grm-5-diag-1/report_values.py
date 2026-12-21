"""Render the numerical sections of the report from the paired observations."""
from core import *
def lookup(k,**kw):
 x,=[r for r in readtab(k)if all(r[f]==str(v)for f,v in kw.items())]
 return x
def pc(x):return f'{float(x)*100:.2f}%'
def fmt(x):return f'{int(x):,}'
def grid():
 def g(m,measure):
  d=lookup('grid-ci',arm='DV',mode=m,goal='all',t=0,measure=measure)
  return '{:.2f} [{:.2f}, {:.2f}]'.format(*(100*float(d[j])for j in ['estimate','low','high']))
 items=['交叉面板降幅用 L2 减 L3，正数表示下降。以下按世界整体配对，单位为百分点，方括号内为 95% 区间。','',
 '|DV 条件|L2 末|L3 首块|降幅|自主降幅减该条件降幅|','|---|---:|---:|---:|---:|']
 for m,tag in [('grid','自主'),('pre','标准属性前缀'),('rev','交换属性前缀'),('submit','给定归约后，仅测提交')]:
  r=lookup('grid-seeds',arm='DV',mode=m,goal='all',t=0,seed='all')
  items.append('|'+tag+'|'+pc(r['L2'])+'|'+pc(r['L3'])+'|'+g(m,'drop')+'|'+('基准'if m=='grid'else g(m,'difference'))+'|')
 items.extend(['','给出正确列同时固定了若干步历史和工作栈，差值描述的是在这组受控条件下还会退化多少，不能解释为某个模块的精确因果份额。下表保留其他臂的方向，避免将主臂结论直接推广。','','|交叉双问|自主 L2 → L3|标准前缀 L2 → L3|交换前缀 L2 → L3|给定归约后 L2 → L3|','|---|---:|---:|---:|---:|'])
 for a in ARMS:
  def one(m):
   v=lookup('grid-seeds',arm=a,mode=m,goal='all',t=0,seed='all');return pc(v['L2'])+' → '+pc(v['L3'])
  items.append('|'+a+'|'+'|'.join(one(m)for m in ['grid','pre','rev','submit'])+'|')
 return '\n'.join(items)
def late():
 items=['## 5　同题恢复与旧面板对账','','以下是新 2,048 组的四答全对率。L3 首块后的时点用来描述同题变化，未据此重新选权重。','','|臂|L2 末|L3 第 256 步|L3 第 512 步|L3 末|L4 末|L5 末|','|---|---:|---:|---:|---:|---:|---:|']
 for a in ARMS:
  items.append('|'+a+'|'+'|'.join(pc(lookup('transitions',arm=a,panel='new',subset='all',stage=s)['rate'])for s in STAGES)+'|')
 items.extend(['','![六个时点](figures/trajectory.svg)','','对 L2 末正确、L3 首块失去的同一组与同一种子，跟踪其后是否再次四答全对。各时点不能相加，曾恢复按并集计算。','','|臂|首块丢失|曾恢复|L3 第 512 步对|L3 末对|L4 末对|L5 末对|只曾短暂恢复|','|---|---:|---:|---:|---:|---:|---:|---:|'])
 for a in ARMS:
  row=lookup('recovery',arm=a,panel='new',subset='all',seed='all')
  items.append('|'+a+'|'+'|'.join(fmt(row[k])for k in 'lost ever correct_2 correct_3 correct_4 correct_5 transient'.split())+'|')
 v=lookup('transitions',arm='DV',panel='new',subset='all',stage=STAGES[-1])
 s=lookup('recovery',arm='DV',panel='new',subset='all',seed='all')
 items.extend(['',f"DV 到 L5 末共成功 {fmt(v['current'])} 个组次，其中 {fmt(v['kept'])} 个在 L2 末已经成功，{fmt(v['gained'])} 个在 L2 末还没有成功。首块丢失后到末点重获的 {fmt(s['correct_5'])} 个属于前一项。总分回升包含不同来源。",'','### 已知旧面板','','旧题曾用于父版评测。这里是同身份对账及事后追踪，不与新世界合并。每格为 L2 末到 L3 首块的成功数，分母分别为 224、14,112、14,336 个组次。','','|臂|旧 32 组|旧其余 2,016 组|旧完整 2,048 组|旧完整末点|','|---|---:|---:|---:|---:|'])
 for a in ARMS:
  def old(k):
   r=lookup('transitions',arm=a,panel='old',stage=STAGES[1],subset=k)
   return fmt(r['base'])+' → '+fmt(r['current'])
  final=lookup('transitions',arm=a,panel='old',stage=STAGES[-1],subset='all')
  items.append('|'+a+'|'+'|'.join(old(k)for k in ['first32','rest','all'])+'|'+fmt(final['current'])+'|')
 items.extend(['','[恢复分解](tables/recovery.csv) · [逐种子六时点模式](tables/histories.csv) · [父版回溯对账](tables/prior.csv)'])
 return '\n'.join(items)
if __name__=='__main__':
 print(grid());print(late())
