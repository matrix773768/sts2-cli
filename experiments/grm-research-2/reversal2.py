"""Independent condition check, development evidence only. Never reads a confirm trajectory."""
from base2 import *
from menus2 import cn
from brpanel import prefix,query,public,supported,check_source
import rproof2 as pro
from rproof2 import root
K='retest'
def schedule():
 x=readtab('conditional-worlds');y=readtab('contexts-dev');d=read(U/'assay-dev.gz')
 assert [int(q['seed'])for q in x]==[int(q['seed'])for q in y]==[q['seed']for q in d]
 def net(q):return int(q['T'])-int(q['A'])
 u=[]
 for i in range(0,len(d),2):
  for src,v in [('four',x),('natural',y)]:
   if net(v[i])*net(v[i+1])<0:
    for j in [i,i+1]:
     r=d[j].copy();r.update(section=src,direction=int(np.sign(net(v[j]))),path=None)
     u.append(r)
 prior=read(U/'exchange.gz');items=read(X/'examples.json')
 for entry in items:
  seq=entry['pair'];v=[x for x in prior if x['pair']==seq]
  assert len(v)==2 and v[0]['home']==v[1]['away']and v[0]['away']==v[1]['home']
  for j,z in enumerate(v):
   f=z['ref'];p=V/f['path'];t=z['step'];q=next(a for a in read(p)['query']if a['step']==t)
   menu=z['cards']+['~'];assert menu.count(v[0]['home'])==menu.count(v[0]['away'])==1
   r=dict(seed=f['seed'],section='exchange',hash=f['source'],pre=q['hash'],step=t,path=f['path'],name=v[0]['home'],seq=seq,
    t=menu.index(v[0]['home']),a=menu.index(v[0]['away']),pick=menu.index(z['home']),menu=menu,direction=(1-2*j)*(entry['net']//2))
   u.append(r)
 assert len(u)==len(set(x['seed']for x in u))==60
 assert Counter(r['section']for r in u)==dict(natural=20,four=26,exchange=14)
 for i,r in enumerate(u):r['keys']=[pair('dev',4096+i*128+h)for h in range(128)]
 assert len({tuple(k)for r in u for k in r['keys']})==7680
 p=U/'retest.gz';put(p,u)
 tag('retest-check',dict(at=now(),data=bind(p),protocol=lock('streams')['engines'],files=files('reversal2.py rproof2.py RETEST.md'),planned=15360))
def plan(job):
 import bv
 j,r=job;guard()
 s=r['seed'];t=r['step'];p=V/r['path']if r['path']else U/'race/replicate'/f'{s}-L.gz'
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
 if not (X/'retest-check.json').exists():schedule()
 a=unbind(lock('retest-check')['data']);t=time.monotonic();q=[];total=0;omits=Counter()
 with ProcessPoolExecutor(3,initializer=pro.boots)as pp:
  for j,(r,n,f)in enumerate(pp.map(plan,enumerate(a),chunksize=1)):
   q.append(r);total+=n
   if f:omits[f]+=1
   if j%10==9:update('retest-pre',j+1,len(a),t)
 tag('retest-admit',dict(at=now(),total=total,admit=q,blocked=omits,source=fh(X/'retest-check.json')))
 print(total,omits,now(),left())
def work(n):
 c=lock('retest-admit');assert c['source']==fh(X/'retest-check.json')
 a=c['admit'];count=len(a);t=time.monotonic();total=0
 with ProcessPoolExecutor(n,initializer=pro.boots)as pp,ProcessPoolExecutor(1,initializer=pro.second)as pv:
  for j in range(0,count,6):
   guard();assert left()>4500 and not (X/'confirm-summary.json').exists()
   stop=min(j+6,count)
   for i in range(j,stop):assert unbind(a[i])['file']==bind(root(K,i,'tasks'))
   tasks={pp.submit(pro.produce,K,i):i for i in range(j,stop)};receipts=[]
   for f in as_completed(tasks):receipts.append(pv.submit(pro.compare,K,tasks[f],f.result()))
   total+=sum(r.result()for r in receipts)
   if True:update('retest-dev',stop,count,t,total=total)
 assert total==c['total']
 print(now(),total)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='prepare':fit()
  else:work(int(sys.argv[1]))
