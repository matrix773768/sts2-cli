"""Identical final join; only the interrupted natural source needs the unclosed-entrance proof path."""
from bind3 import *
def item(args):
 if args[0]=='roots'and args[1]==427:
  from chain import inspect_tail
  v=inspect_tail(427)
  assert v['seed']==args[2]and set(v['cost'])==set(args[3])
  return v
 return inspect(args)
def bind(tag,lock,workers=6):
 start=clock();base=Q/'matched'/tag
 keys=lock['methods']['keys'];root=tag=='roots';role='root'if root else 'fight'
 n=lock['n']if root else lock['m']
 seeds=read(Q/'roster.gz')['worlds'][role];total=Counter();cost={k:Counter()for k in keys}
 failures=[];chunk=[];idx=0
 with ProcessPoolExecutor(workers)as pool:
  it=pool.map(item,[(tag,i,x['seed'],keys)for i,x in enumerate(seeds[:n])])
  for (i,y),m in zip(bands(tag),it,strict=True):
   assert i==m['i'] and y['P']['role']==m['role']
   for k in keys:
    a=y[k];assert a['seed']==m['seed'] and a['units']==len(m['digest'][k])
    for z,h in zip(a['rows'],m['digest'][k],strict=True):
     if h is None:assert not z['ok'];continue
     assert z['ok'] and [z['entry'],z['hp'],z['win'],z['potions'],round(z['cpu']*1e9),z['open'],z['tape']]==h
    cost[k].update(m['cost'][k])
   total.update(m['proof']);failures.extend([[i]+r for r in m['failure']])
   chunk.append(m)
   if len(chunk)==32 or i+1==n:
    check();progress('bind',tag=tag,done=i+1,n=n)
    put(base/f'{idx}.gz',chunk);idx+=1;chunk=[]
 report=read(Q/'review'/tag/'done.json');assert total['full']==report['check']['raw']and total['events']==report['check']['roots']
 assert total['open']==report['check']['actions']
 stats=dict(at=now(),seconds=clock()-start,tag=tag,count=idx,n=n,failures=failures,total=total,cost=cost)
 put(base/'done.json',stats);print(tag,now(),idx,total,len(failures))
