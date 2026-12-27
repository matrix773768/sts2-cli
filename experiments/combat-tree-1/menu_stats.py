"""Unweighted requests within a stratum, edge-weighted duplicate rates.
Every new request starts a new scope, including later W15 widening."""
from menus import *
import numpy as np
def collect():
    groups=defaultdict(list)
    detail=[];av=[]
    def summary(u):
        n=len(u);tot=u.sum(axis=0);cols=dict(zip(K,tot,strict=True))
        ratio=lambda a,b:1-cols[a]/cols[b]
        return dict(requests=n,once=int((u[:,2]==1).sum()),twice=int((u[:,2]==2).sum()),thrice=int((u[:,2]==3).sum()),
          cache_hits=int(cols['cache']),invocations=int(cols['inventory']),**{k:cols[k]/n for k in K[5:]},
          raw_endpoints=(cols['wins']+cols['queue'])/n,
          repeats=ratio('unique','nodes'),rescan=ratio('first','nodes'),repeat_edges=ratio('first_edges','edges'),
          total_nodes=int(cols['nodes']),total_edges=int(cols['edges']),saved_edges=int(cols['edges']-cols['first_edges']),
          p50_nodes=np.percentile(u[:,5],50),p95_nodes=np.percentile(u[:,5],95),p95_edges=np.percentile(u[:,6],95),max_edges=int(u[:,6].max()))
    for i,r in enumerate(roster()):
        k=r['rank'];base0=group(r,0)
        for a in ARMS_M:
            z=get(f'menus/{k}-{a}.gz');b=base0[a];equal(z,b,a,False)
            assert len(z['D'])==sum(x[0]==1 for x in z['K'])
            q=describe(b,a)
            matrix=np.asarray([[x[0],0,*x[2:]] for x in z['K']],dtype=np.int64)
            assert matrix[:,6].sum()==q['edges'],(k,a,matrix[:,6].sum(),q['edges'])
            assert np.all(matrix[:,5]==matrix[:,2]*matrix[:,10])
            assert np.all(matrix[:,6]==matrix[:,2]*matrix[:,11])
            if a in ('W0','W15'):
                assert q['aug']==sum(x[0]==2 for x in z['K']) and q['slow']==sum(x[0]==3 and x[3] for x in z['K'])
            for role,label in enumerate(['all','root','widen' if a=='W15' else 'inner','mu','decision','solo_mu']):
                u=matrix[matrix[:,0]==role] if role else matrix
                if not len(u):continue
                data=summary(u)
                groups[r['room'],a,label].append(u)
                detail.append(dict(room=r['room'],rank=k,arm=a,role=label,**data))
    for (room,a,label),v in groups.items():
        av.append(dict(room=room,arm=a,role=label,battles=len(v),**summary(np.concatenate(v))))
    table('MENUS.csv',detail);table('MENUS_AVG.csv',av)
    print(sum(v['requests'] for v in av if v['role']=='all'),'requests')
if __name__=='__main__':collect()
