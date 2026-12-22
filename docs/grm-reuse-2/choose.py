"""Development-only selector. One independent stop for each of D and E."""
from common import *
def choose():
 gate=codecheck('development');metrics=[];curves=[];winner={};snapshot={};t=time.monotonic()
 for e,c in enumerate(names('dev')):
  d=path('pred/dev',c);snapshot[c]=block(d)['hash']
  assert fh(path('private',c))==gate['private'][c]and block(d)['inputs']==gate['bound'][c]
 for i,c in enumerate(names('dev')):
  d=load(path('pred/dev',c));v=load(path('private',c))
  assert np.array_equal(v['id'],d['id'])and np.bincount(v['layer']).tolist()==[32]*4
  from syntax import vector
  rows=np.arange(128);cache={}
  for j,k in enumerate(d['arms'].tolist()):
   rank=d['rank'][:,j];assert np.all((rank>=0)&(rank<=32))
   hit=0
   for u in rows[rank!=0]:
    pred=d['ids'][u,j,rank[u]-1];key=(u,pred)
    if key not in cache:cache[key]=int(np.array_equal(vector(v['vx'][u],5,pred),v['vy'][u]))
    hit+=cache[key]
   metrics.append(dict(env=c,arm=k,n=128,hit=hit,calls=np.where(rank==0,32,rank).sum(),ns=d['timing'][:,j].sum()))
  if i%8==0 or i==31:progress('choose',i+1,32,t,'choose.py')
 for m in 'DE':
  options=[]
  for depth in [32,64,96]:
   arms=[m+str(j)+'-'+str(depth)for j in range(7)]
   subset=[x for x in metrics if x['arm']in arms]
   hit=sum(x['hit']for x in subset);n=sum(x['n']for x in subset)
   assert n==7*32*128
   stats=dict(arm=m,trees=depth,hit=hit,n=n,rate=hit/n,ns=sum(x['ns']for x in subset),
    per_seed=' '.join(str(sum(x['hit']for x in subset if x['arm']==a))for a in arms))
   curves.append(stats);options.append((-hit,stats['ns'],depth))
  winner[m]=min(options)[-1]
 signed('selection',dict(at=now(),selected=winner,dev=snapshot,results=table('selection',metrics),curve=table('learning',curves),
  files=filegroup('choose.py development.json plan.json tables/learning.csv tables/selection.csv')))
 print(winner,[(r['arm'],r['trees'],r['rate'])for r in curves])
if __name__=='__main__':
 with job('choose'):choose()
