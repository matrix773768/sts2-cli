"""Conditional case diagnosis. These six cases stay in exploration."""
from strongss import *
PICKS=['w1012Boss-1','w1122Boss-1','w1082Boss-0','w1171Boss-1','w1292Boss-0','w0991Boss-0']
def register_cases():
    data=get('cont/ecompare/plan.json')
    orders=[x for x in data['rows']if x['r']['key']in PICKS]
    assert len(orders)==6
    register_rows(orders,'cases',19,data['compare'],'explore')
def cases(phase,n):
    from pairedss import rows_for
    full=rows_for(results(phase,n))
    cheap=rows_for(results(phase,n,1))
    for x,y in zip(full,cheap,strict=True):
        assert x['name']==y['name'] and x['key']==y['key']
        if y['bad']:x['miss_cheap']=y['bad']
        else:
            for k in ('delta','hp','rescue','lose','baseU','testU','se'):x['por_'+k]=y[k]
    for name in sorted({r['name']for r in full}):
        z=[q for q in full if q['diff']and not q['bad']and not q.get('miss_cheap')and q['name']==name]
        if not z:continue
        print(name,len(z),sum(r['por_delta']*r['delta']<0 for r in z),statistics.mean(r['delta']for r in z),
              statistics.mean(r['por_delta']for r in z))
        if phase=='cases':
            for r in z:print(r['key'],*[round(r[k],2)for k in('delta','se','por_delta','por_se','rescue','lose')])
    info(save(f'score/{phase}-paired.gz',orjson.dumps(full)))
if __name__=='__main__':
    if sys.argv[1]=='plan':register_cases()
    else:cases(*sys.argv[1:])
