"""Larger limits for development-only disagreements unresolved at 10k."""
from suffix7 import *
def extra(limit):
    pins();limit=int(limit);a=tab('PILOT_PRICE.csv');st=elapsed()
    jobs=sorted({(int(t['i']),int(t['k']),int(t['base']),int(t['h'])) for t in a if not t['old']})
    def task(ix):
        i,k,b,h=ix;dest=f'recheck/advanced{limit}/{i}-{k}-{b}-{h}.gz'
        if (OUT/dest).is_file():return
        r=group('pilot')[i]
        with old.serve('v1',MODELS)as base,ref()as alt:
            v=get(f'scan/{i}-{k}.gz')['games'][str(b)];u=old.roots(v)[h]
            f=frozen(base,Reader(alt,r),u['s'],b,0,limit,h,path(v['T'][h]))
            save(dest,f)
            print(ix,f['n'],f['info'],elapsed()-st)
    with ThreadPoolExecutor(min(len(jobs),3))as pool:list(pool.map(task,jobs))
    results=[]
    for i,k,b,h in jobs:
        q=get(f'recheck/advanced{limit}/{i}-{k}-{b}-{h}.gz')
        for t in a:
            if (i,k,b,h)!=tuple(int(t[y])for y in ('i','k','base','h')):continue
            price=q['info']['cost']
            if price:assert F(price)-F(t['new'])>=F(t['guarantee'])
            results.append(dict(i=i,k=k,b=b,h=h,arm=t['arm'],mode=t['mode'],states=q['n'],limit=limit,
                status=q['info']['reason']or 'exact',old=price,new=t['new'],gain=str(F(price)-F(t['new']))if price else '',promise=t['guarantee'],paid=t['paid']))
    table('EXTENDED'+str(limit)+'.csv',results)
if __name__=='__main__':extra(sys.argv[1])
