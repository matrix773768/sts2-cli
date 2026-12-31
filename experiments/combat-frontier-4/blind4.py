"""A second, non-scoring hidden-world perturbation against each locked observation."""
from cohort4 import *
def sweep(lo,hi):
    data=unpack();guard(True)
    with closing(Client(TAG,W/'shadow'/f'swap-{lo}-{time.time_ns()}.log'))as h:
        for j in range(lo,min(hi,len(data))):
            p=W/f'shadow/{j}.gz'
            if p.exists():continue
            y=get(W/f'trial/0-{j}-F.gz')['result'];z=measure(h,dict(**request(data[j],F),check=True))
            record(p,z);assert z['checks']==len(y['tape'])and y['tape']==z['tape']and y['settled']==z['settled']
            for v,u in zip(y['log'],z['log'],strict=True):
                assert all(v[k]==u[k]for k in ('rank','state','value','a','work'))
                assert all(v['ledger'][k]==u['ledger'][k]for k in v['ledger']if k!='ns')
            if j%5==0:print(j,now(),flush=True)
if __name__=='__main__':sweep(*map(int,sys.argv[1:]))
