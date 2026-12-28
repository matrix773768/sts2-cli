"""Pre-registered development panels. Fixed continuation streams never feed the host."""
from scout import *
from collections import defaultdict
from statistics import quantiles
DEV='night-dev.json'
def register():
    rows=oldrows(); seen=set(CASES)
    tune=CASES[:]; hold=[]
    for t,room,n in [(tune,'Normal',40),(tune,'Weak',8),(hold,'Normal',28),(hold,'Weak',10)]:
        for k in rows:
            if k not in seen and rows[k]['room']==room and sum(rows[y]['room']==room for y in t)<n:
                seen.add(k);t.append(k)
    rest=[k for k in rows if k not in seen]
    assert set(rows[k]['donor']for k in rows).isdisjoint({x['donor']for x in get('panel.gz')['items']})
    assert len(tune)==48 and len(hold)==38
    rec=dict(tune=tune,hold=hold,rest=rest,dev='historic only',keys={k:r['key'] for k,r in rows.items()},
             primary=['D0','W0','D1','C640'],controls=['R','G','C'],budgets=[15000,60000,240000],
             labels=160,label_salt='first-stage-price',continuation='G1/ticket12',unpaid='exclude incomplete ticket across all arms',
             fight='same initial and condition / continuous independent replanning / failures reported',
             variants='tune only adapt proposals then compare top candidates on hold separately',
             corpus=pin(OUT/'panel.gz'),when=time.time())
    save(DEV,rec)
    table('DEVELOPMENT.csv',[dict(rank=k,role=role,**{a:rows[k][a]for a in ['donor','room','enemy']})for role in ['tune','hold','rest']for k in rec[role]])
def rootset(role='tune'):
    spec=get(DEV);rows=oldrows()
    ks=spec[role]if isinstance(role,str)else role
    return [rows[k] for k in ks if spec['keys'][k]==rows[k]['key']]
def parallel(runs,n,job):
    jobs=iter(runs)
    def guarded(i):
        for j,x in jobs:
            guard()
            job(i,j,x)
    with ThreadPoolExecutor(n)as pool:list(pool.map(guarded,range(n)))
def label(role,workers=5):
    spec=get(DEV);rows=rootset(role)
    def collect(i,j,r):
        k=r['rank'];path=f'label/{k}.gz'
        if (OUT/path).exists():return
        salt=number(spec['label_salt'],r['key'])
        with service('v1')as h:
            v=quote2(h,r,handle('D0'),flags=32,n=spec['labels'],shift=salt)
        scores=ys(v)
        valid=sum(min(row)>=0 for row in zip(*scores))
        save(path,dict(valid=valid,salt=salt,rank=k,run=v))
        print(k,valid,round(v['wall']/1e9,2),flush=True)
    parallel(enumerate(rows),int(workers),collect)
def assess(k,v):
    rec=get(f'label/{k}.gz');w=rec['run'];y=ys(w)
    if k=='30210'and len(v['F'])>20:
        w=get(f'label/{k}-slate.gz')['run']
        y=ys(w)
    assert [x[:9]for x in w['F']]==[x[:9]for x in v['F']if x[0]==0][:len(y)]
    valid=[i for i,t in enumerate(zip(*y))if min(t)>=0]
    assert len(valid)==rec['valid'] and valid
    return [fmean(q[t]for t in valid)for q in y]
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
