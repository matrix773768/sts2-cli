"""Only for a host with zero request bytes. Keep absent clock evidence explicit.
The block loop and all certification rules are identical to the frozen reader."""
from review import *
import review as prior
def calc(q):
 z=q['result'];h=z['host']
 if 'decode_ns'in h:return prior.calc(q)
 assert not h.get('request_bytes',0)and not h.get('reply_bytes',0)
 # Zero host request decodes. Final episode read/decode is a separate timer.
 copy=q|dict(result=z|dict(host=h|dict(decode_ns=0)))
 return dict(prior.calc(copy),noHostDecode=1)
def task(arg):
 gc.disable();tag,g,s,pooln=arg;p=Q/'runs'/tag;plan=read(p/'plan.json');h=fh(p/'plan.json')
 base=plan['base'];k,arr=plan['groups'][g];isfight=base not in ('root','fight')
 b=read(p/'blocks'/f'{g}.json')
 assert b['plan']==h and [b['arm'],b['ids']]==[k,arr]
 out=[]
 for i in arr[s::pooln]:
  tm=time.process_time();tick=clock();obj=index(p,i,k,plan,h)
  cfg=plan['cfgs'][k if isfight else obj['role']]
  rows=[];batch=[];proof=Counter();tapes=[];counts=Counter();j=0
  for q,c in zip(obj['data'],obj['configs'],strict=True):
   assert q['seed']==obj['seed']and c==dict(cfg,**({'tx_force':c['tx_force']} if base=='Droot'else{}))
   if not q['verified']:
    assert q['status']in ['native','ActionLimit'];rows.append(dict(ok=False,status=q['status']))
    counts['bad']+=1;tapes.append([q['status']]);batch.append([]);continue
   ck=checkall(q,c,isfight);proof.update(ck)
   w=q['world'];f=w['settled'];j+=len(f)
   counts.update(ok=1,roots=len(w['search_log']),steps=len(w['tape']),cpu=q['cpu'],open=ck['actions'])
   tapes.append([w['status']if q['status']!='ActionLimit'else q['status'],sig(w['tape']),f[-1]['hp']if f else None,sum(m['potions']for m in f),ck['roots'],q['cpu']])
   if isfight:
    rows.append(calc(q));batch.append(list(routes(w)))
   else:rows.append(dict(ok=True,rooms=len(f),cpu=q['cpu']*1e-9,roots=ck['roots'],steps=len(w['tape'])))
  r=obj['row']
  assert r['observer']==sig(tapes) and r['counts']==counts and r['fights']==j
  out.append(dict(i=i,arm=k,role=r['role'],seed=r['seed'],sample=r['sample'],units=r['units'],fights=j,rows=rows,rm=batch,check=proof,
    readCpu=time.process_time()-tm,reader=clock()-tick))
 return out
def unpacked(tag):
 p=Q/'review'/tag;stats=read(p/'done.json')
 for i in range(len(stats['blocks'])):yield from read(p/f'{i}.gz')
def run(tag,workers='8',*args):
 gc.disable();check();start=clock();p=Q/'runs'/tag;plan=read(p/'plan.json');d=Q/'review'/tag
 x=read(p/'done.json');h=fh(p/'plan.json');assert h==x['plan'] and not(d/'done.json').exists()
 groups=plan['groups'];w=int(workers)
 # Homogeneous blocks, separately timed including cold start and publication.
 blocks=[];proof=Counter();count=Counter();seen=set()
 with ProcessPoolExecutor(w)as pool:
  list(pool.map(time.sleep,[.06]*w));cold=clock()-start
  for g,(k,arr)in enumerate(groups):
   if paused():return
   if not g%8:check();progress('review',tag=tag,block=g+1,total=len(groups))
   t=clock();path=d/f'{g}.gz'
   parts=list(pool.map(chunk,[(tag,g,s,w)for s in range(min(len(arr),w))]))
   out=sorted((z for batch in parts for z in batch),key=lambda z:z['i'])
   assert [z['i']for z in out]==arr
   for z in out:
    assert (z['i'],k) not in seen;seen.add((z['i'],k))
    count.update(units=z['units'],fights=z['fights'],bad=sum(not r['ok']for r in z['rows']));proof.update(z['check'])
   if path.exists():
    assert [stable(a)for a in out]==[stable(a)for a in read(path)]
   else:put(path,out)
   blocks.append(dict(k=k,duration=clock()-t,cpu=sum(z['readCpu']for z in out),units=sum(z['units']for z in out),n=len(arr),
     bytes=path.stat().st_size,ids=arr))
 assert len(seen)==x['transactions']and all(x[k]==count[k]for k in ['bad','units','fights'])
 report=dict(tag=tag,plan=h,check=proof,totals=count,seconds=clock()-start,cold=cold,blocks=blocks,metrics=RM,at=now())
 put(d/'done.json',report);print(tag,now(),count,round(report['seconds'],2),sum(z['bytes']for z in blocks),proof)
def chunk(params):return task(params)
def stable(r):return {k:v for k,v in r.items()if k not in ('reader','readCpu')}
