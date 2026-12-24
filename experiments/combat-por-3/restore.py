"""Separate cold process, target comparisons and option-stage ledger. Never on timed path."""
from work import *
from bind3 import link
import pocold,copy
def recover(v):
 tag,i,j,k,trace=v;p=Q/'runs'/tag
 obj=get(p,i,k);b=read(p/'plan.json')['base'];natural=b in ['root','fight']
 cfg=obj['configs'][j];q=obj['data'][j];assert q['verified']
 if natural:
  new=polab.full(obj['seed'],cfg)
 else:
  d,role=retrieve(b,i);sel=obj['row']['sample'];ix=sel[0]if sel else j
  if trace:cfg=dict(cfg,trace=True,detail2=True)
  new=poentry.battle(poentry.encounter(d,ix),cfg)
  assert link(d,ix,new)==link(d,ix,q)
 checkall(new,cfg,not natural)
 a=tone(q,not trace,trace);b0=tone(new,not trace,trace)
 assert a==b0,(v,pocold.field_diff(a,b0))
 if trace:
  assert all(all(g[l]==u[l]for l in g if l not in ['ns','labels','dups','ranking'])for g,u in zip(q['world']['por']['light']['routes'],new['world']['por']['light']['routes'],strict=True))
 key=f'{tag}-{i}-{j}-{k}';digest=dump(polab.base/(key+'.br'),new)
 return dict(job=v,path=key,sha=digest[0],semantic=sig(a),cpu=new['cpu'],roots=len(new['world']['search_log']))
def cold(tag,lock,cases):
 jobs=[];keys=lock['methods']['keys']
 for role in ('Droot','Dfight','roots','fights'):
  n=lock['n'if role in ('Droot','roots')else'm']
  for i in (0,1,n//2,n-1):
   for k in ['source']if role[0]=='D'else keys:
    data=get(Q/'runs'/role,i,k)['data'];hits=[j for j,q in enumerate(data)if q['verified']]
    if hits:jobs.append([role,i,hits[-1],k,False])
 for v in cases:
  for k in keys:
   job=[v['tag'],v['i'],v['j'],k,True]
   if job not in jobs:jobs.append(job)
 path=Q/'cold'/tag;start=clock();polab.prepare(path,lock['build'],jobs)
 with ProcessPoolExecutor(6,initializer=proc,initargs=(path,mp.Value('i',0)))as pool:
  rows=list(pool.map(recover,jobs[::-1]))
 put(path/'done.json',dict(rows=rows,seconds=clock()-start,at=now()))
 print(tag,len(rows),sum(v['roots']for v in rows))
def stages(q):
 w=q['world'];z=w['search_log'];r=w['por']['light']['routes'];ct=Counter();rows=[]
 for j,(t,g)in enumerate(zip(z,r,strict=True)):
  options=t['options'];active=tuple(commit(t,w))
  accepted={k:(m,u)for k,m,u in g['labels']}
  assert len(g['labels'])==len(accepted)
  action=t.get('chance_override',t.get('chosen'));ct['roots']+=1
  ct['sentinel']+=sum(v[2]>=17 for v in g['offers'])
  ct['duplicate']+=len(g['dups']);ct['light']+=g['light'];ct['admitted']+=g['rt'][22]
  cost={};line=[];ct['reserved']+=len(g['ranking'])
  assert len(g['offers'])==len(g['ranking'])+sum(v[2]>=17 for v in g['offers'])
  for k,(rank,h,plan,reason,changes,back)in enumerate(g['ranking']):
   assert [plan,h,reason]==g['offers'][k]
   m,u=accepted.get(k,(None,None));c=m is not None and 'scores'in t and not options[m]['end'].get('terminal')
   price=m is not None and action==m;actual=price and tuple(u)==active
   assert price==actual
   win=m is not None and bool(options[m]['end'].get('terminal')and options[m]['end']['hp']>0)
   ct.update(accepted=int(m is not None),C=int(c),after=int(price),actual=int(actual),win=int(win),changing=int(changes>0),back=back)
   ct['purpose'+str(reason)]+=1
   line.append([rank,h,k,m,int(c),int(price),int(actual),int(win),reason,changes,back])
  rows.append([j,t['step'],line])
 return ct,rows
def shadow(i):
 key=read(Q/'protocol.json')['methods']['A'];tag='pilot'if key=='A48'else 'dose'
 x=get(Q/'runs'/tag,i,key);a=heritage(i);cfg=dict(config(key,True),trace=True)
 reports=[];metrics=Counter();proof=[]
 for j,old in enumerate(x['data']):
  if not old['verified']:continue
  new=poentry.battle(poentry.encounter(a,j),cfg);checkall(new,cfg,True)
  l=tone(old,False,True);r=tone(new,False,True);assert l==r,pocold.field_diff(l,r)
  c,v=stages(new);reports.append([j,v]);metrics.update(c);proof.append([j,sig(l),new])
 dump(polab.base/f'{i}.br',proof);put(polab.base/f'{i}.gz',reports)
 return dict(id=i,n=len(reports),metrics=metrics)
def run(tag,workers='8'):
 lock=read(Q/'protocol.json');p=Q/'shadow'/tag
 assert fh(Q/'build'/lock['build']/'por.exe')==lock['binary']
 check();start=clock();polab.prepare(p,lock['build'],dict(stage='untimed-replay',ids=32))
 with ProcessPoolExecutor(int(workers),initializer=proc,initargs=(p,mp.Value('i',0)))as pool:
  records=list(pool.map(shadow,range(32)))
 metrics=Counter()
 for r in records:metrics.update(r['metrics'])
 info=dict(records=records,metrics=metrics,seconds=clock()-start,at=now())
 put(p/'done.json',info);print(tag,metrics,now())
