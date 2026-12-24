"""Development-only verification of donor and conditional recovery before locking."""
from work import *
def exercise(i):
 s=heritage(i)['seed'];out=[]
 for k in ['P','L']:
  cfg=dict(config(k),trace=True)if k=='P'else config(k);tick=clock();q=polab.full(s,cfg)
  c=checkall(q,cfg,False)
  if k=='P':assert not c['combat']
  size=dump(polab.base/f'{i}-{k}.br',q)
  g=q['world'];j,step,ix,key=rootsel(q);unit=poentry.encounter(q,j)
  sv=clock()-tick;tick=clock();b,force=openroot(q,j,step)
  h=dict(config('P'),trace=True,tx_force=force)
  z=poentry.battle(b,h);checkall(z,h,True)
  first=z['world']['search_log'][0];assert first['step']==step
  if k=='P':
   t=g['search_log'][ix];assert position(t,g)==position(first,z['world'])
   assert commit(t,g)==commit(first,z['world'])
   for name in ('options','prefixes','scores','stats','chosen','actor'):
    assert t.get(name)==first.get(name),name
  length=dump(polab.base/f'{i}-{k}-fight.br',z)
  out.append(dict(index=i,role=k,natural=size[1],recovered=length[1],naturalS=sv,recoveredS=clock()-tick,steps=g['steps'],roots=len(g['search_log']),encounters=len(g['settled']),cut=step))
 return out
def run(tag,build,workers='8'):
 p=Q/'test'/tag;w=int(workers);check()
 assert not (Q/'protocol.json').exists()
 start=clock();polab.prepare(p,build,list(range(8)))
 with ProcessPoolExecutor(w,initializer=proc,initargs=(p,mp.Value('i',0)))as pool:
  data=[v for group in pool.map(exercise,range(8))for v in group]
 info=dict(seconds=clock()-start,records=data)
 print(tag,now(),info['seconds'],sum(x['natural']for x in data),sum(x['recovered']for x in data))
 put(p/'result.json',info)
