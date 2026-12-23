"""Same real candidate menu, different natural decks. Model sensitivity probes, no synthetic combat label."""
from legacy2 import *
def sample():
 groups=defaultdict(list)
 for i,u in enumerate(historic()):
  for x in u['offers']:
   men=tuple(sorted(x['card']))
   if len(set(men))!=3:continue
   groups[x['a'],men].append((i,u['s'],x['t'],(x['card']+['~'])[x['base']]))
 out=[];seen=set()
 for stage in (2,1):
  for diff,quota in ((True,192),(False,96)):
   buckets=[g for (a,m),g in groups.items()if a==stage and len(g)>=2]
   rand=random.Random(seed('real-pairs',stage,diff));rand.shuffle(buckets)
   for g in buckets:
    rand.shuffle(g)
    got=next(((a,b)for a,b in itertools.combinations(g,2)if a[1]!=b[1]and (a[-1]!=b[-1])==diff and not {a[1],b[1]}&seen),None)
    if got is None:continue
    seen.update(r[1]for r in got);out.append([stage,diff,got]);quota-=1
    if not quota:break
 print(len(seen),Counter((a,d)for a,d,_ in out))
 put(U/'sample.gz',out)
def entry(t,ref):
 import public8
 a=read(V/ref['path']);w=a['world'];v=next(r for r in a['query']if r['step']==t);r=next(r for r in w['rows']if r['step']==t)
 q=public8.query(w,r,v);assert sig(q)==v['hash']
 return q
def act(q,donor=None,inject=False):
 if donor:
  d=donor['public']['deck']
  c=q['decision']['candidates']
  new=[dict(v,projection=dict(v['projection'],deck=d+v['projection']['deck'][len(q['public']['deck']):]))for v in c]
  q=dict(q,public=dict(q['public'],deck=d),decision=dict(q['decision'],candidates=new))
 y=score(q,inject)
 names=[cn(x['projection']['deck'][-1])for x in q['decision']['candidates'][:3]]+['~']
 return names[int(y.argmax())],y.tolist()
def run():
 import bv
 if not (U/'sample.gz').exists():sample()
 items=read(U/'sample.gz');pool=sources();t=time.monotonic()
 for i in range(0,len(items),48):
  p=U/f'sensitivity/{i:04d}.gz'
  if p.exists():continue
  out=[]
  for a,d,pair in items[i:i+48]:
   q=[entry(m,pool[j])for j,s,m,name in pair]
   same=lambda v:sorted(sig(o['projection']['deck'][-1])for o in v['decision']['candidates'][:3])
   if same(q[0])!=same(q[1]):out.append(None);continue
   row=[]
   for j,r in enumerate(q):
    (idx,s,step,own),donor=pair[j],pair[1-j][-1]
    assert pool[idx]['seed']==s
    y,prob=act(r);assert y==own
    alt,g=act(r,q[1-j]);truth,f=act(r,None,True)if a==2 else (y,prob)
    row.append(dict(seed=s,step=step,chosen=own,other=donor,swap=alt,post=truth,base=prob,swap_prob=g,post_prob=f,preBoss=r['public']['boss'],mapBoss=r['boss'],deck=[cn(c)for c in r['public']['deck']],hp=r['public']['hp'],relics=r['public']['relics'],cards=[cn(o['projection']['deck'][-1])for o in r['decision']['candidates'][:3]]))
   out.append(dict(act=a,diff=d,items=row))
  put(p,out);update('sensitivity',i+len(out),len(items),t)
def summary():
 groups=defaultdict(list);cases=[];omitted=0
 for p in sorted((U/'sensitivity').glob('*.gz')):
  for z in read(p):
   if not z:omitted+=1;continue
   a=z['act'];rows=z['items'];d=z['diff']
   groups[a,d].append([sum(x['swap']!=x['chosen']for x in rows),sum(x['swap']==x['other']for x in rows),sum(x['post']!=x['chosen']for x in rows)])
   cases.append(z)
 out=[]
 for (a,d),ls in groups.items():
  z=np.array(ls);b=rng('swap',a,d).integers(len(z),size=(10000,len(z)))
  v=z[:,1]if d else z[:,0];ci=np.quantile(v[b].mean(1)/2,[.025,.975])
  out.append(dict(act=a,disagree=d,pairs=len(ls),swap_diff=z[:,0].sum(),to_donor=z[:,1].sum(),both_to_donor=int((z[:,1]==2).sum()),post_diff=z[:,2].sum(),low=ci[0],high=ci[1]))
 put(X/'sensitivity.json',dict(groups=out,omitted=omitted));put(U/'donors.gz',cases);print(out,omitted)
if __name__=='__main__':
 with job():run();summary()
