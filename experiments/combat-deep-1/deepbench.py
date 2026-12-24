"""Time and verify full matrices on fixed historical donors. Never use admission outcomes."""
from pobase import *
import deepdev as dev,deepplan as plan,deepcert,deepnative as nd,deepread,polab,poentry,gc
def choose(a,i):
 w=a['world'];opts=w['search_log']
 D={r['step']for r in w['por']['additional']}
 B={r['step']for r in a['result']['b_receipts']};C={r['step']for r in a['result']['c_receipts']}
 def target(z):
  obs=w['depth']['obs'][z['step']][0];step=z['step']
  tests=[step in B,step in D,bool(obs['top']),step in C,z['count']<=1,
     z['count']>=36,z['has_reference']and z['count']>1,z['count']in range(2,9)]
  return (not bool(obs['top']),not tests[i%8],nd.coord('pilot',i,step))
 return min(range(len(opts)),key=lambda k:target(opts[k]))
def task(args):
 gc.disable()
 i,stage=args
 path=polab.base;f=path/'index'/f'{i}.gz'
 if f.exists():return read(f)
 s=dev.donor(i);j=dev.ids(i);b=poentry.encounter(s,j)
 a=poentry.battle(b,dict(PARENT,inspect=True));k=choose(a,i)
 deepread.one(a,PARENT,len(b['prefix']),True)
 w=a['world'];t=w['search_log'][k]
 d=3 if stage=='d3'else 2
 test=stage=='probe';key=2 if test else 8
 x,m=plan.offline(a,k,b,K=key,K0=1 if test else 2,depth=d)
 u=deepcert.inspect(b,m.tape,x)
 dest=path/'traces'/f'{i}.br';dev.compact(dest,dict(a=a,x=x,k=k,proof=u))
 z=dict(i=i,j=j,k=k,step=t['step'],pub=x['public'],entry=b['hash'],room=b['room'],enc=b['enc'],act=b['act'],
  N=len(x['book']['pool']),mode=x['book']['mode'],calls=x['calls'],wins=len(x['book']['wins']),cost=x['seconds'],check=u,
  stop=x['stop'],features=x['character'],keys=key,depth=d,arms={'root':dict(artifact=bind(dest,path))})
 put(f,z)
 return z
def run(tag,build,stage,N='32',workers='7'):
 dev.loop(tag,build,[[i,stage]for i in range(int(N))],task,int(workers))
