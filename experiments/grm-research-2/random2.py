"""Independent condition check, development evidence only. Never reads a confirm trajectory."""
from base2 import *
from menus2 import cn
from brpanel import prefix,query,public,supported,check_source
import rproof2 as pro
from rproof2 import root
K='random'
def schedule():
 v=unbind(lock('rerun')['data']);assert len(v)==864
 refs={int(u['seed']):u['hash']for u in readtab('worlds-replicate')}
 assert set(refs)==set(ids('dev')[:5120])
 rows=[];seen=set()
 for j,u in enumerate(v):
  s=u['s'];assert s not in seen;seen.add(s)
  y=u['info'];t=u['step']
  assert y['case']in ['StampedeCard','Tremble']
  rows.append(dict(seed=s,hash=refs[s],step=t,seq=u['seq'],name=y['case'],t=y['target'],a=y['other'],pick=y['b'],menu=y['menu'],copy=y['n'],pre=u['pre'],gap=u['score'],keys=[pair('dev',4*j+h)for h in range(4)]))
 assert len({tuple(q)for r in rows for q in r['keys']})==3456
 p=U/'assay-dev.gz';put(p,rows)
 tag('random-check',dict(at=now(),data=bind(p),protocol=lock('streams')['engines'],files=files('random2.py rproof2.py RANDOM.md'),predetermined='development only, not part of the undisturbed final comparison'))
def plan(job):
 import bv
 j,r=job;guard()
 s=r['seed'];t=r['step'];p=U/'race/replicate'/f'{s}-L.gz'
 assert fh(p)==r['hash'];w=read(p)
 q=query(w,t);assert sig(q)==r['pre']
 v=public(q);reason=supported(v);d=v['pre'];boss=q['boss']
 assert boss==d['boss']and not q['after']
 assert [cn(o['projection']['deck'][-1])for o in q['decision']['candidates'][:3]]+['~']==r['menu']
 styles=[dict(name=k,state=v['states'][r[k]],base=prefix(w,[t],[r[k]]))for k in ['t','a']]
 tg=[dict(hp='actual',enc=boss,key=u)for u in r['keys']]
 obj=dict(summary=dict(source=r,view=v),groups=[]if reason else [dict(styles=styles,targets=tg)])
 p=root(K,j,'tasks');put(p,obj)
 rec=[]
 for g,h,req,state,names in pro.specs(obj):
  assert req['origin']==s and req['enc']==boss and req['hp']=='actual'
  z=pro.single.enter(req);m=z['fields']['trace']['source'];check_source(state,m)
  assert m['deck']==state['deck']and m['hp']==state['hp']and m['act']==d['act']
  rec.append([sig(req),sig(z['entry']),sig(z['opening']),sig(m['instances']),z['opening']['hp']])
 xp=root(K,j,'pre');put(xp,dict(file=bind(p),receipts=rec,exclude=reason))
 return bind(xp),len(rec),reason
def fit():
 if not (X/'random-check.json').exists():schedule()
 a=unbind(lock('random-check')['data']);t=time.monotonic();q=[];total=0;omits=Counter()
 with ProcessPoolExecutor(1,initializer=pro.boots)as pp:
  for j,(r,n,f)in enumerate(pp.map(plan,enumerate(a),chunksize=6)):
   q.append(r);total+=n
   if f:omits[f]+=1
   if j%192==191:update('assay-pre',j+1,len(a),t)
 tag('random-admit',dict(at=now(),total=total,admit=q,blocked=omits,source=fh(X/'random-check.json')))
 print(total,omits,now(),left())
def work(n):
 c=lock('random-admit');assert c['source']==fh(X/'random-check.json')
 a=c['admit'];count=len(a);t=time.monotonic();total=0
 with ProcessPoolExecutor(n,initializer=pro.boots)as pp,ProcessPoolExecutor(1,initializer=pro.second)as pv:
  for j in range(0,count,12):
   guard();assert left()>4500 and not (X/'confirm-summary.json').exists()
   stop=min(j+12,count)
   for i in range(j,stop):assert unbind(a[i])['file']==bind(root(K,i,'tasks'))
   tasks={pp.submit(pro.produce,K,i):i for i in range(j,stop)};receipts=[]
   for f in as_completed(tasks):receipts.append(pv.submit(pro.compare,K,tasks[f],f.result()))
   total+=sum(r.result()for r in receipts)
   if stop%48==0 or stop in (12,count):update('assay-dev',stop,count,t,total=total)
 assert total==c['total']
 print(now(),total)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='prepare':fit()
  else:work(int(sys.argv[1]))
