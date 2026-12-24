"""Read only independent acceptance differences. Not development data, never feed to DEEP."""
from pobase import *
import tgmetrics as m,tgpanel as p,tgcase,gc
def reason(u,v):
 d=m.delta(dict(world=u),dict(world=v),u['tg'],v['tg'])
 a=d['step'];j=d['commit'];assert j!=None and j<=a
 h=next(t for t in u['search_log']if t['step']==j)
 t=next(t for t in v['search_log']if t['step']==j)
 offer=m.decision(u,h);base=m.decision(v,t)
 x=offer['commit'];y=base['commit'];left=u['tg'][j];right=v['tg'][j]
 assert left['b']==right['b']and left['ids']==right['ids']and left['menu']==right['menu']
 rows=u['tg'][j:j+len(x)]
 ab=next((r for r in rows if r['post']['n']['used']>r['prior']['n']['used']),None)
 before=t['target']['root']['n'];witness=None
 num=next((i for i,q in enumerate(t['options'])if q['actions']==x),None)
 co=t.get('co',{}).get('local')
 if x[0]not in t['order']:stage='blocked lead'
 elif num is None:stage='missing completion' if offer['selected']!=None else 'price/replan'
 elif t.get('por_replaced')==num or 'chance_override'in t or 'first_override'in t:stage='quote'
 elif co and co[0]==num and co[1]!=num:stage='H/F'
 else:stage='ranking/other'
 if u['settled'][0]['win']!=v['settled'][0]['win']:
  lo=next(r['step']for r in u['tg']if r['b']['round']==left['b']['round'])
  def display(w):
   return [dict(step=r['step'],action=m.action(r),enemies=r['b']['enemies'],ids=r['ids'],round=r['b']['round'],hp=r['b']['hp'],event=r['event'],queue=r['queue'],effects=r['effects'],memory=r['post'])for r in w['tg'][lo:]if r['b']['round']==left['b']['round']]
  witness=dict(P=display(u),alternative=display(v),leads=[h['order'],t['order']],nomination=[offer,base],trial='independent_holdout_never_reuse')
 return dict(stage=stage,t=a,plan=j,kind=d['kind'],atRevelation=d['reveal'],wasLegal=x[0]in t['order'],spent=before['used'],
  parentCode=m.code(h),armCode=m.code(t),shift=int(ab!=None),sameCards=int(d['kind']=='target only')),witness
def checkone(q):
 gc.disable()
 i,j,arms=q;rows=[];flips=[]
 u=read(p.getfile('confirm',i,j,'P'))['record']['world']
 for k in arms:
  v=read(p.getfile('confirm',i,j,k))['record']['world']
  out,full=reason(u,v);f=u['settled'][0];z=v['settled'][0]
  r=dict(i=i,j=j,k=k,s=u['world'],enc=f['enc'],net=z['hp']-f['hp'],wins=int(z['win'])-int(f['win']),**out)
  rows.append(r)
  if full:flips.append(dict(**r,**full))
 return rows,flips
def run(w='5'):
 v=defaultdict(dict);work=[];s=[]
 for r in read(Q/'read/confirm.gz'):v[r['i'],r['j']][r['arm']]=r
 for (i,j),a in v.items():
  changed=[k for k in ['F','F1']if a[k]['tape']!=a['P']['tape']]
  if changed:work.append([i,j,changed])
 rows=[];flips=[]
 with ProcessPoolExecutor(int(w))as pool:
  for g,h in pool.map(checkone,work):rows+=g;flips+=h
 for k in ['F','F1']:
  a=[r for r in rows if r['k']==k];stored=read(X/'primary.json')['pairs'][k+'-P']
  assert len(a)==stored['tapeDifferent'] and sum(bool(r['net'])for r in a)==stored['hpDifferent']
  for name in sorted({r['stage']for r in a}):
   m0=[r for r in a if r['stage']==name]
   s.append(dict(arm=k,stage=name,n=len(m0),onlyFirstTarget=sum(r['sameCards']for r in m0),earlyPlan=sum(r['plan']<r['t']for r in m0),
    differentHP=sum(r['net']!=0 for r in m0),hpPlus=sum(r['net']>0 for r in m0),hpMinus=sum(r['net']<0 for r in m0),saved=sum(r['wins']>0 for r in m0),lost=sum(r['wins']<0 for r in m0)))
 table(X/'acceptance-stage.csv',s);put(Q/'checks/acceptance-differences.gz',rows);put(Q/'checks/acceptance-flips.gz',flips)
 put(X/'holdout.json',dict(status='acceptance-only. Excluded from DEEP.',allDiff=bind(Q/'checks/acceptance-differences.gz',Q),allFlips=bind(Q/'checks/acceptance-flips.gz',Q),primaryFlips=[r for r in flips if r['k']=='F1']))
 print(now(),len(work),len(rows),len(flips))
