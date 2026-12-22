"""Recheck action traces, stage curves and leakage controls on development only."""
from common import *
import cpu
def dev():
    p=check()
    rows=pool_rows(visible('development'))
    checks=[];summary=[];branches=[]
    for net in ['flat','roles']:
        for seed in (30011,30029):
            path=D/'learn'/net/str(seed)
            assert seed not in p['seeds']
            ok=[];panel=defaultdict(list)
            for j,v in enumerate(rows):panel[v[0]].append(j)
            for step in p['steps']:
                v=unpack(path/f'dev{step}.gz')
                out=measure(rows,v['actions'])
                assert out==v['results'] and summarize(rows,out)==v['summary']
                a=np.array([r[3]==0 and r[2]==z[4] for z,r in zip(rows,out)])
                ok.append(a)
                summary.append(dict(net=net,seed=seed,step=step,**v['summary'],logical=len(out),executed=sum(r[4]for r in out),reads=sum(r[5]for r in out),cells=sum(r[6]for r in out),work=sum(r[7]for r in out),invalid=sum(bool(r[3]) for r in out),controllers=sum(v['physical'])))
                for cell,idx in panel.items():
                    checks.append(dict(net=net,seed=seed,step=step,cell=cell,n=len(idx),right=sum(a[idx]),prev_keep=sum(ok[-2][idx]&a[idx])if len(ok)>1 else '',lost=sum(ok[-2][idx]&~a[idx])if len(ok)>1 else '',new=sum(~ok[-2][idx]&a[idx])if len(ok)>1 else '',first_keep=sum(ok[0][idx]&a[idx]),always=sum(np.stack(ok)[:,idx].all(0))))
            safety()
    table('development',summary);table('development-detail',checks)
    print('replayed',sum(a['logical']for a in summary))
if __name__=='__main__':
    with job('dev-accounting'):dev()
