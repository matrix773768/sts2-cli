"""Immutable contract and executable bindings before review-only data are opened."""
from envcx import *
def frozen():
    files=['start.json','sample.json','roles.json','counts/e.gz','counts/t.gz','data/train.npz','data/train.json',
           'model/group.json','model/extra.json','results/tune.gz','results/second.gz','orders/t.gz']
    for tag in ('local','view2','grid'):files.extend([f'bin/{tag}/pin.json',f'bin/{tag}/tree9.exe'])
    return {k:digest(OUT/k)for k in files}
def locked():
    verify()
    a=get('freeze.json')
    assert frozen()==a['files'] and digest(DOC/'LOCK.md')==a['agreement']
    for name,h in a['code'].items():assert h==digest(HOME/name),name
    return a
def lock():
    verify()
    t=get('sample.json')
    assert len(t['check'])==32 and len(set(x['i']for x in t['check']))==32
    assert all(x['i']not in get('roles.json')['online_exclude']for x in t['check'])
    totals={}
    for label in ('clock','inverse'):
        rows=[get(f'live/{label}/{k}.gz')['runs']for k in t['tune']]
        totals[label]={m:statistics.mean(p[m]['wall']for p in rows)/1e6 for m in rows[0]}
    for key in t['tune']:
        a,b=[get(f'live/{label}/{key}.gz')['runs']for label in ('clock','inverse')]
        for m in ['V4','rank0','same','fit']:
            assert all(a[m]['s'][k]==b[m]['s'][k]for k in ('j','menu','columns','risk'))
    v=dict(head=HEAD,at=now(),files=frozen(),baseline=HISTORY,code=code(),agreement=digest(DOC/'LOCK.md'),
         model='V4',seeds=[3701,6419],k=3,shallow=12,ref=96,weights='paired average',source='same root action only',
         methods=['same','V4','fit','more','rank0'],extra={'more':dict(k=4,fuel=59160)},timing=totals,
         primary=['V4-fit MAE at k3, fixed targets','V4-fit excess deep cost at k3 independent grid','V4-same final commitment U, 64 roots'],
         scorer='b7',domain=2447,columns=16,planning='same R12 unchanged',bootstrap=[46230,8192],region='root physical only',
         labels='DEV only; historical reuse. No promotion.',roles=get('roles.json')['registry'])
    info(totals,save('freeze.json',v))
    export('FREEZE.json',json.dumps(v,indent=2,ensure_ascii=False).encode()+b'\n')
    locked()
if __name__=='__main__':lock()
