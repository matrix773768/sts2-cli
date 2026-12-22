"""Compare actual realized tasks from both training streams without access to any evaluation outcomes."""
from base import *
def run():
 cfg=codecheck('freeze')
 rows=[];start=time.monotonic()
 for j in range(cfg['ns']):
  for phase in range(8):
   def pair(s):
    return [load(path(f'{s}/pretrain/{j}/{arm}',phase))for arm in 'FG']
   f,g=pair('samples');a,b=pair('lineage')
   assert all(np.array_equal(f[k],g[k])for k in ['lengths','bg','new','which','links','x','parent','col'])
   same=a['formula'][:,0]==b['formula'][:,0]
   assert np.array_equal(a['formula'][same],b['formula'][same])
   assert np.array_equal(a['mode'],b['mode'])
   n=len(same);modes=np.bincount(a['mode'])
   assert n==32768 and f['change'].shape==g['change'].shape==(n,8,3)
   storage=0;at=0;visible=0;exposed=0;tags=0
   for u,m in enumerate(f['lengths'].tolist()):
    k=m*256;sl=slice(storage,storage+k);ix=slice(at,at+256)
    assert np.array_equal(f['y'][sl].reshape(256,m)[same[ix]],g['y'][sl].reshape(256,m)[same[ix]])
    par=f['parent'][sl].reshape(256,m);vis=(par>=0).any(1)
    assert not vis[a['mode'][ix]==0].any()and vis.sum()<=128
    visible+=vis.sum();tags+=(par>=0).sum()
    exposed+=((a['mode'][ix]>0)&(m>1)).sum()
    storage+=k;at+=256
   assert storage==len(f['x'])and at==n
   rows.append(dict(seed=SEEDS[j],phase=phase+1,n=n,R=modes[0],I=modes[1],M=modes[2],matched_formulas=same.sum(),
     paired_queries=n*8,paired_context_rows=storage,masked_by_design=n//2,eligible_nonrandom=exposed,with_marks=visible,marks=tags))
  progress('paired-streams',j+1,cfg['ns'],start)
 table('coupling',rows)
 print(now(),len(rows),sum(x['matched_formulas']for x in rows))
if __name__=='__main__':
 with job('paired-data-audit'):run()
