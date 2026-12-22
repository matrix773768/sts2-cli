"""One block contains plans, native actions, FULL commitments, and a second tape receipt."""
from brbase import *
from brpanel import panel_task,request,check_source,supported
def boots():
 global single
 import bv,single,order9
 single.U=U;single.binaries=order9.binaries
 assert order9.binaries()==lock('streams')['engines']
 single.start()
def second():
 global active
 import bv,order9,single,active
 single.binaries=order9.binaries;active.U=U;active.start_reader()
def specs(obj):
 for g,x in enumerate(obj['groups']):
  for ik,t in enumerate(x['targets']):
   d={}
   for v in x['styles']:
    q=request(v['base'],t);h=sig(q)
    if h in d:d[h][-1].append(v['name'])
    else:d[h]=[g,ik,q,v['state'],[v['name']]]
   yield from d.values()
def play(path,h):
 start=time.perf_counter()
 p=U/path;assert fh(p)==h;o=read(p);z=[];cpu=single.meter()
 for g,ik,q,state,names in specs(o):
  t=time.perf_counter();a=single.meter();entry=single.enter(q)
  check_source(state,entry['fields']['trace']['source'])
  b=single.meter()
  m=single.fight(q,entry)
  z.append(dict(g=g,k=ik,n=names,req=sig(q),initial=sig(entry['entry']),board=sig(entry['opening']),mask='generated_active' if q['hp']=='full'and m['spent']else '',prep=b-a,cpu=single.meter()-a,seconds=time.perf_counter()-t,**m))
  gc.collect(0)
 return dict(plan=h,cpu=single.meter()-cpu,seconds=time.perf_counter()-start,rows=z)
def root(k,i,base='fights'):return U/base/k/f'{i:05d}.gz'
def produce(k,i):
 p=root(k,i);spec=root(k,i,'tasks');h=fh(spec)
 if not p.exists():
  guard()
  try:put(p,play(rel(spec),h))
  except Exception:
   put(U/f'incidents/{k}-{i}-{time.time_ns()}.json',dict(plan=h,trace=traceback.format_exc()));raise
 return bind(p)
def compare(k,i,ref):
 t=time.monotonic()
 a=root(k,i,'proof');b=root(k,i,'tasks')
 if a.exists():
  w=read(a);assert w['ref']==ref and w['plan']==fh(b)
  return w['total']
 v=unbind(ref);assert v['plan']==fh(b)
 acc=Counter();aud=[];count=0
 for (g,j,q,state,names),r in zip(specs(read(b)),v['rows'],strict=True):
  assert r['g']==g and r['k']==j and names==r['n']and sig(q)==r['req']
  assert r['proof']=='FULL'and r['net']==r['hp']-r['end']and bool(r['end']>0)==r['win']
  assert r['hp']==state['hp'if q['hp']=='actual'else'max']
  for m in 'bc':
   n=r['counts'].get(m+'_submitted',0)
   assert n==r['counts'].get(m+'_passed',0)
   acc[m]+=n
  active.slot.write_bytes(raw(q));active.tr.stdin.write(raw(dict(seed=q['seed'],tape=r['tape']))+b'\n');active.tr.stdin.flush()
  x=orjson.loads(active.tr.stdout.readline())
  assert x['count']==1 and not x['open']and sig(x)==r['boundary']
  f,=x['fights']
  assert sig(f['permanent'])==r['initial']and sig(f['opening'])==r['board']
  assert f['entry']==r['opening']and f['hp']==r['end']and f['win']==r['win']and f['potions']==r['spent']
  assert f['enc']==q['enc']and [a[1]for a in f['actions']]==r['tape']
  aud.append([r['req'],r['boundary'],[f['win'],f['hp'],f['potions']]])
  count+=1
 put(a,dict(plan=fh(b),ref=ref,total=count,counts=acc,receipts=aud,seconds=time.monotonic()-t))
 return count
def play_all(k,count,n=7,batch=28):
 t=time.monotonic();total=0
 with ProcessPoolExecutor(n,initializer=boots)as pp,ProcessPoolExecutor(2,initializer=second)as rr:
  for j in range(0,count,batch):
   end=min(count,j+batch)
   pending={pp.submit(produce,k,i):i for i in range(j,end)};jobs=[]
   for f in as_completed(pending):jobs.append(rr.submit(compare,k,pending[f],f.result()))
   total+=sum(f.result()for f in jobs)
   update(k,end,count,t,fights=total)
 print('verified',total,time.monotonic()-t)
def menus(k,n):
 import bv
 rows=read(U/f'design/{k}.gz')[:n];assert len(rows)==n
 c=Counter()
 for j,r in enumerate(rows):
  p=root(k,j,'tasks')
  if p.exists():continue
  a=panel_task(r,j);reason=supported(a['summary']['view'])
  if reason:a.update(groups=[],blocked=reason);c[reason]+=1
  put(p,a)
 print('plans',k,n,c)
if __name__=='__main__':
 with job():
  k=sys.argv[1];n=int(sys.argv[2])
  if sys.argv[3]=='menus':menus(k,n)
  play_all(k,n,int(sys.argv[4]))
