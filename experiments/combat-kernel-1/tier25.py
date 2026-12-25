from common25 import *
def lock(path,build,ablation,proof):
    h=ensure(6e9)
    raw=read(K/path/'review.json');dev=read(K/ablation/'review.json')
    proofrow=read(K/proof/'review.json')
    assert proofrow['rows']==dev['rows']==64 and proofrow['checks']>0
    assert not raw['unresolved']
    spec=read(K/path/'start.json')
    assert spec['build']==build and spec['mode']=='fight'
    ratios=raw['ratios'];best=min((a for a in spec['arms']if a not in ('N','P')),key=lambda k:ratios[k+'/N'][0][0])
    ok=dev['ratios'][best+'/N'][0][0]<1 and ratios[best+'/N'][0][0]<1
    per=elapsed_store(K/path)/raw['rows']
    sec=read(K/path/'done.json')['seconds']/raw['rows']
    tiers=[dict(n=n,seconds=sec*n,bytes=per*n,reserve=per*n*2.5+6e9)for n in (2048,512,128)]
    target=next((v['n']for v in tiers if ok and h['free']-v['reserve']>71e9),0)
    v=dict(at=now(),health=h,tiers=tiers,n=target,build=build,best=best,arms='P,N,'+best,
       pilot=path,ablation=ablation,proof=proof,qualification=fh(K/'qualify/pass.json'),
       roster=read(K/'open.json')['hold'],witness={x:fh(K/x/'review.json') for x in (proof,ablation,path)},
       files=sources(H25),early_stop='no point gain on either measurement or semantic discrepancy')
    emit(K/'lock.json',v);print(v['n'],v['best'],tiers)
if __name__=='__main__':lock(*sys.argv[1:])
