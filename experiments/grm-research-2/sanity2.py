"""A separate direct check of every controlled repeat, and accounting across all three condition panels."""
from base2 import *
def run():
 from menus2 import net
 import bv
 le,model=net()
 rows=[];summary=[];g=defaultdict(list)
 schedule=lock('stack-check')['rows'];scores=readtab('stack-worlds')+readtab('stack-case')
 assert len(schedule)==len(scores)
 err=0;total={};allkeys=set();guard()
 for i,((ix,j,off,n),item)in enumerate(zip(schedule,scores,strict=True)):
  if i%72==0:guard()
  if item['excluded']:continue
  f=read(U/f'tasks/stack/{i:05d}.gz');d=f['summary']['source'];v=f['summary']['view']
  resolver=read(U/f'proof/stack/{i:05d}.gz');world=unbind(resolver['ref'])
  assert int(item['seed'])==d['seed']and int(item['donor'])==f['summary']['donor']['seed']
  assert world['plan']==resolver['plan']==fh(U/f'tasks/stack/{i:05d}.gz')
  byname={};indices={r['name']:r['state']for r in f['groups'][0]['styles']}
  for r,y in zip(world['rows'],resolver['receipts'],strict=True):
   name,=r['n'];assert y[0]==r['req']and y[1]==r['boundary']
   assert y[2][0]==r['win']and y[2][1]==r['end']
   byname.setdefault(name,[]).append(int(y[2][0]))
  # Recreate network inputs from original native option records. Insert the validated card before each projection suffix.
  src=read(U/'race/replicate'/f"{d['seed']}-L.gz");w=src['world'];original=next(r for r in w['rows']if r['step']==d['step'])
  where=next(k for k in range(3)if k not in [d['t'],d['a']]);opts=original['opts']
  local={}
  for key,k in [('0',3),('t',d['t']),('u',where)]:
   T=key+'t';A=key+'a'
   assert len(byname[T])==len(byname[A])==n
   assert int(item[key+'T'])==sum(byname[T]) and int(item[key+'A'])==sum(byname[A])
   local[key]=(sum(byname[T])-sum(byname[A]))/n
   pre=opts[k]['deck'];s=len(opts[3]['deck'])
   inputs=[dict(q,deck=pre+q['deck'][s:])for q in opts]
   for j0,what in [(d['t'],T),(d['a'],A)]:
    assert [w['cards'][m]for m in inputs[j0]['deck']]==indices[what]['deck']
   fam=le.Family(w['cards'],w['maps']);items=[(fam,fam.state(y))for y in inputs];fam.finish()
   z=le.probability(model,items,'cpu').astype(np.float64)
   p=np.log(np.clip(z,1.e-7,None))-np.log(np.clip(1-z,1.e-7,None))
   margin=p[d['t']]-p[d['a']];diff=abs(margin-float(item['score'+key]))
   assert diff<1.e-7,(i,k,diff)
   err=max(diff,err);local['score'+key]=margin
  if n==4:
   for act in ['all',str(v['pre']['act'])]:g[item['card'],act].append(local)
  else:
   assert byname['ta']==byname['0t']and byname['ua']==byname[item['U']]
   for label,code in [('0t','0a'),('tt','ta'),('ut','ua'),('ShrugItOff','0a'),('Cinder','0a')]:
    x=np.array(byname[label])-byname[code]
    h=rng('local',i,label);q=h.choice(x,(30000,n),replace=True).mean(1)
    l,u=np.quantile(q,[.025,.975])
    rows.append(dict(seed=item['seed'],option=label,against=code,n=len(x),saved=sum(x>0),lost=sum(x<0),gain=x.mean(),lo=l,hi=u))
 for (card,act),v in g.items():
  a=np.array([[z[k]for k in ['score0','scoret','scoreu','0','t','u']]for z in v])
  p,q,s,m,n,u=a.T
  diff=m-n
  summary.append(dict(card=card,act=act,n=len(v),lowered=int(sum(q<p)),from_target=int(sum((p>0)&(q<=0))),to_target=int(sum((p<=0)&(q>0))),base_positive=int(sum(p>0)),repeat_positive=int(sum(q>0)),base_edge=p.mean(),repeat_edge=q.mean(),baseline=m.mean(),repeat=n.mean(),neutral=u.mean(),primary=diff.mean(),companion=(u-n).mean()))
  if act=='all':
   for name,arr in [('0minusT',diff),('uminusT',u-n)]:
    check=next(r for r in readtab('stack')if r['card']==card and r['measure']==name)
    assert float(check['mean'])==arr.mean()
 tab('case-shifts',rows);tab('direction',summary)
 for kind,title in [('random','conditional'),('retest','retest'),('stack','stack')]:
  counts=Counter()
  for file in sorted((U/'proof'/kind).glob('*.gz')):
   r=read(file);f=U/'tasks'/kind/file.name
   assert fh(f)==r['plan']
   q=read(f);t=[tuple(v['key'])for g0 in q['groups']for v in g0['targets']]
   assert len(set(t))==len(t)and not allkeys.intersection(t)
   allkeys.update(t)
   counts.update(fights=len(r['receipts']),b=r['counts'].get('b',0),c=r['counts'].get('c',0),keys=len(t),ties=sum(1 for v in r['receipts']if not v[2][0]))
  comp=read(X/('audit-'+title+'.json'))['cost']
  assert all(comp[k]==counts[k]for k in ['b','c','fights'])and comp['deaths']==counts['ties']
  total[kind]=dict(**comp,keys=counts['keys'])
 put(X/'assays.json',dict(reconstruction=err,conditions=total,keys=len(allkeys),cost=dict(sum([Counter(v)for v in total.values()],Counter()))))
 print(err,len(allkeys),total)
if __name__=='__main__':
 with job():run()
