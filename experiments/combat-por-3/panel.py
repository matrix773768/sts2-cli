"""Prespecified development reductions; all candidate selection stops here."""
from review import *
from statistics import fmean,median
import numpy as np
def avg(rows,key):
 return fmean(v[key]for v in rows)
def detail(rows):
 if not rows:return {}
 a=Counter()
 for v in rows:
  for k,x in v.items():
   if isinstance(x,(int,float)):a[k]+=x
 return a
def perf(rows):
 v=detail(rows)
 return dict(battles=len(rows),cpu=avg(rows,'cpu'),native=v['open'],cond=v['cond'],cRows=v['cRows'],roots=v['roots'],light=v['light'],
  protected=v['rescue'],upgrade=v['rescued'],fallback=v['fallback'],hold=v['held'],extra=v['extra'],primary=v['primary'],plan=v['plan'],
  reason1=v['up1'],reason2=v['up2'],reason3=v['up3'],direct=v['instant'],deep=v['deep'])
def coverage(rows,label='p'):
 def q(a):return float(np.quantile(a,.95)) if a else None
 def rate(a):return fmean(a) if a else None
 def ratio(a,b):return a/b if b else None
 u=detail(rows);f=[v for v in rows if v.get(label+'Best'if label=='p'else 'highTop' if label=='union'else 'only384')is not None]
 z=[v[label+'Gap']for v in f if v[label+'Gap']is not None]
 k='pOpen'if label=='p'else 'highNative'
 return dict(roots=len(rows),need=len(f),comparable=len(z),ownOnly=sum(v['best']is not None for v in rows)-len(z),missing=len(f)-len(z),
   none=len(rows)-len(f),recall=u['recall']/len(rows),head=u['headRecall']/len(rows),actual=u['sameAction']/len(rows),commit=u['sameCommit']/len(rows),
   directP=u['Pdirect'],deepP=u['Pdeep'],directHit=u['directHit'],deepHit=u['deepHit'],higher=sum(x<-.0001 for x in z),lost=u['lost'],winsP=u['pWin'],new=u['won'],
   avgGap=rate(z),meanLoss=rate([max(x,0)for x in z]),p95Gap=q(z),near=rate([x<=.5 for x in z]),nearAll=ratio(sum(x<=.5 for x in z),len(f)),
   **{'near'+str(x):rate([v<=x for v in z])for x in (.05,.25,1.)},native=u['native'],refSteps=u[k],save=1-u['native']/u[k],light=u['light'],rescue=u['rescue'],
   p50=median([r['latency']for r in rows]) if rows[0]['latency']else None,p95=q([r['latency']for r in rows])if rows[0]['latency']else None)
def compare(a,b):
 assert len(a)==len(b)
 return [x for x,y in zip(a,b)if x['ok']and y['ok']]
def collect(tags):
 vec=defaultdict(dict)
 for tag in tags:
  for v in unpacked(tag):
   k=v['arm'];i=v['i'];assert i not in vec[k]
   vec[k][i]=v['rows']
 return vec
def paireddev(vec,n,keys):
 data=[]
 for name in keys:
  sums=Counter();total=0;hp=[];win=[];cpu=[];pot=[];rows=[];miss=0
  for i in range(n):
   a=vec[name][i];p=vec['P'][i]
   x=compare(a,p);y=compare(p,a);total+=len(p);miss+=len(p)-len(x)
   if not x:continue
   assert all(v['entrance']==r['entrance']for v,r in zip(x,y))
   hp.append(avg(x,'hp')-avg(y,'hp'));win.append(avg(x,'win')-avg(y,'win'))
   pot.append(avg(x,'potions')-avg(y,'potions'));cpu.append(avg(x,'cpu'))
   rows.extend(x)
  data.append(dict(n=n,arm=name,all=total,missing=miss,anc=len(hp),hpD=fmean(hp),winD=fmean(win),potD=fmean(pot),meanCPU=fmean(cpu),**perf(rows)))
 return data
def summarize(n):
 tags=['pilot','fixed','dose']+(['dev']if n>32 else [])
 vec=collect(tags);keys=[k for k in vec if len(vec[k])==n]
 return paireddev(vec,n,keys)
def run(tag,n='32'):
 v=summarize(int(n));put(Q/f'{tag}.json',v)
 for row in v:print(row['arm'],*[round(row[k],5)for k in ('hpD','winD','meanCPU','native','protected','upgrade','reason2','missing')])
 print(now())
