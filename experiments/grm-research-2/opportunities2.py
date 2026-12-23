"""New development starts, with no outcome-based selection. One official FULL tape per identity."""
from base2 import *
from pilot2 import boot,launch,result,block
from menus2 import net,hist
import safety2
def protected(j):
 import pilot2
 return safety2.check(j,pilot2.ww,launch,j)
def prepare(n):
 assert n in [2048,3072,4096,5120,6144,8192]
 tag('opportunities',dict(at=now(),pool='training',n=n,order=sig(ids('training')[:n]),decision='GRM-RESEARCH-2/OPPORTUNITIES.md',files=files('opportunities2.py copy2.py OPPORTUNITIES.md')))
def openreader():
 global weights
 import pilot2
 pilot2.replay(None)
 weights=net()
def parse(a):
 import public8
 from od_models import qualify
 from handoff2 import transition
 w=a['world'];q={v['step']:v for v in a['query']};r={x['step']:x for x in w['rows']}
 z=hist(a);le,model=weights;fam=le.Family(w['cards'],w['maps'])
 items=[(fam,fam.state(o))for x in z['offers']for o in r[x['t']]['opts']]
 if items:
  fam.finish()
  for x,p in zip(z['offers'],le.probability(model,items,'cpu').reshape(-1,4),strict=True):
   x['prob']=p.tolist();x['hash']=q[x['t']]['hash'];x['visible']=q[x['t']]['boss']
   assert abs(p.max()-p[x['base']])<1e-5
 late=[]
 for k in a['model_requests']:
  if k.get('reason')!='post_boss':continue
  t=k['step'];v=public8.query(w,r[t],q[t]);assert q[t]['hash']==sig(v)
  if transition(v,qualify):
   from menus2 import cn
   names=[cn(u['projection']['deck'][-1])for u in v['decision']['candidates'][:3]]
   late.append(dict(t=t,card=names,base=k['base'],hash=q[t]['hash']))
 return dict(s=z['s'],offers=z['offers'],late=late)
def verify(r):
 import pilot2
 if r[2].startswith('technical/'):return safety2.absent(r),dict(s=r[0],offers=[],late=[])
 v=pilot2.independent(r);a=read(U/r[2])
 assert not a['forced']and not a['model']and v['seed']==r[0]
 return v,parse(a)
def run(n):return safety2.recycle(produce,n)
def produce(n):
 if not (X/'opportunities.json').exists():prepare(n)
 c=lock('opportunities');a=ids(c['pool'])[:c['n']];assert n==len(a)and sig(a)==c['order']
 name='opportunities';t=time.monotonic();d=64
 with ProcessPoolExecutor(10,initializer=boot,initargs=(None,))as pool,ProcessPoolExecutor(2,initializer=openreader)as pro:
  for i in range(0,n,d):
   b=block(name,i//d);h=guard()
   if b.exists():assert read(b)['tasks']==a[i:i+d];continue
   assert left()>12500
   v=a[i:i+d];s=time.monotonic()
   jobs={pool.submit(protected,['race/opportunities',r,'L',None]):j for j,r in enumerate(v)}
   refs=[None]*len(v);reads=refs.copy()
   for f in as_completed(jobs):
    j=jobs[f];refs[j]=f.result();reads[j]=pro.submit(verify,refs[j])
   x=[p.result()for p in reads]
   put(U/f'menus/{i//d:04d}.gz',[z[1]for z in x])
   put(b,dict(tasks=v,refs=refs,reads=[z[0]for z in x],h=h,seconds=time.monotonic()-s))
   update(name,i+len(v),n,t,battles=sum(z[0]['battles']for z in x))
def offers():
 cfg=lock('opportunities');return [x for i in range(0,cfg['n'],64)for x in read(U/f'menus/{i//64:04d}.gz')]
if __name__=='__main__':
 with job():run(int(sys.argv[1]))
