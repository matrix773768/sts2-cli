"""Check post hoc explanations independently, without touching the locked study."""
from impactss import fetch,output,mean,fmt,OUT,HOME,DOC,get,read,save,Counter,info,digest
from spotss import PICKS,PAIR
from math import isclose,sqrt
import runpy,csv
def rows(file):
    return list(csv.DictReader((DOC/(file+'.csv')).read_text('utf8').splitlines()))
def equal(x,y,tol=1.e-6):
    assert isclose(float(x),float(y),rel_tol=0,abs_tol=tol),(x,y)
def check():
    priors={e['r']['key']:e for e in get('cont/hc/plan.json')['rows']}
    primary={t['key']:t for t in rows('HC_DETAIL')if (t['a'],t['b'])==PAIR}
    assert len(primary)==120
    assert get('cont/spot/plan.json')['domain']==61
    assert [p.parent.name for p in (OUT/'cont').glob('*/plan.json')if read(p)['domain']==61]==['spot']
    raw=read(DOC/'SPOT.json')
    tool=runpy.run_path(str(HOME/'demo.py'),run_name='check_proof')
    tool['run'](raw)
    copies={e['key']:e for e in raw}
    data=[]
    for roll in (False,True):
        cells,labels,n,bad=fetch('spot',160,roll)
        assert bad==0 and n==2240 and tuple(labels)==PAIR
        assert set(cells)==set(copies)==set(PICKS)
        for k,(idx,records,plan)in cells.items():
            assert idx=={PAIR[0]:0,PAIR[1]:1}
            h=priors[k]
            assert plan['menu']==h['menu']and plan['r']==h['r']
            assert plan['items']=={p:h['items'][p]for p in PAIR}
            assert plan['base']>>44!=h['base']>>44
            case=copies[k]
            old,new=plan['ids']
            assert [case['expected'][m]['commit']for m in ('2','12')]==[old,new]
            original=primary[k]
            out=case['outcome']
            equal(out['du'],original['du'])
            equal(out['se'],original['se'])
            plus=sum(a[0]==0<b[0] for a,b in records)
            lost=sum(b[0]==0<a[0] for a,b in records)
            hp=[b[0]-a[0] for a,b in records]
            effect=[y+48*((b[0]>0)-(a[0]>0))for y,(a,b)in zip(hp,records,strict=True)]
            mu=sum(effect)/160
            se=sqrt(sum((y-mu)**2 for y in effect)/(159*160))
            equal(mu,mean(hp)+48*(plus-lost)/160)
            x=out['extra'];prefix='por_'if roll else ''
            equal(mu,x[prefix+'delta']);equal(se,x[prefix+'se'])
            if not roll:
                equal(mean(hp),x['hp'])
                assert (plus,lost)==(x['rescue'],x['lose'])
            keep=[b[1]-a[1]for a,b in records if a[0]and b[0]]
            data.append(dict(key=k,method='cheap'if roll else 'b7',n=160,old=old,new=new,
                 du48=original['du'],se48=original['se'],du=fmt(mu,6),se=fmt(se,6),
                 hp=fmt(mean(hp),6),rescued=plus,lost=lost,both=len(keep),paid=fmt(mean(keep),6)if keep else None,
                 sec=fmt(sum(a[7]+b[7]for a,b in records)/1.e9)))
    output('SPOT',data)
    c=get('repeat/spot.gz')['counts']
    assert c['paths']==28 and c['checks']==c['actions']
    baseline=rows('DECISIONS')
    both={r['key']:r for r in rows('DEST_DETAIL')}
    assert len(both)==len(baseline)==519
    for e in baseline:
        t=both[e['key']]
        assert all(e[a]==t[b]for a,b in [('old','baseline_pre'),('new','both_pre'),('old12','baseline_end'),('new12','both_end')])
        equal(t['both_U'],e['postDU'],5.11e-5)
        equal(t['both_preU'],e['preDU'],5.11e-5)
    cells=rows('SPLIT')
    for group in {z['group']for z in cells}:
        subset=[z for z in cells if z['group']==group]
        assert sum(int(z['postDiff'])for z in subset)==120
        equal(sum(float(z['contribution'])for z in subset),sum(float(q['du'])for q in primary.values())/519,3.e-6)
    live=rows('FIRST_COMMIT')
    assert len(live)==260 and sum(int(x['hp'])for x in live)==43
    assert sum(x['bucket']=='opening'for x in live)==sum(k.endswith('-0')for k in primary)
    for x in live:
        if not x['key']:continue
        equal(x['du'],primary[x['key']]['du'])
        assert x['key'].split('-')[0]==x['id']
    rounding=[get(f'repeat/release1/part{j}.json')['c']for j in range(3)]
    suffix=get('verify/suffix.json')
    assert suffix['sheet']==digest(DOC/'SUFFIX.csv') and suffix['pin']==digest(OUT/'bin/route2/pin.json')
    assert suffix['controls']==23544
    order=get('verify/guardcheck.json')
    assert order['sample']==digest(DOC/'ROUTE_EXAMPLE.json') and order['report']['rejected']==1
    bridge=get('verify/dx.gz')
    assert bridge['plan']==digest(OUT/'cont/dx/plan.json')
    dx=dict(n=bridge['n'],fresh=bridge['fresh'],checks=bridge['checked'],sha=digest(OUT/'verify/dx.gz'))
    for a in rows('DEST_STRONG'):
        cut=[q for q in rows('DEST_CHANGED')if (a['old'],a['new'])==(q['old'],q['new'])]
        assert int(a['n'])==dx['n'] and int(a['roots'])==519 and len(cut)==int(a['changed'])
        for field in ('rescue','lost'):assert int(a[field])==sum(int(q[field])for q in cut)
        equal(sum(float(q['du'])for q in cut)/519,a['du'],.000051)
        equal(sum(float(q['hp'])for q in cut)/519,a['hp'],.000051)
    proof=dict(attempts=2*n,per_scheme=n,disjoint_domain=61,repeat=c,suffix=suffix,sort_check=order,destination=dx,
        rounded_fast=sum(int(x.get('rounded_fast',0))for x in rounding),
        max_ulps=max(x.get('max_ulps',0)for x in rounding),kept=120,verified_destinations=len(both),
        spot_plan=digest(OUT/'cont/spot/plan.json'),files={f:digest(DOC/f)for f in
        ['SPOT.csv','SPOT.json','DEST.csv','DEST_DETAIL.csv','SPLIT.csv','FIRST_COMMIT.csv','SUFFIX.csv','ROUTE_EXAMPLE.json',
         'DEST_STRONG.csv','DEST_CHANGED.csv']})
    info(proof)
    if (OUT/'extra-audit.json').exists():assert get('extra-audit.json')==proof
    else:save('extra-audit.json',proof)
if __name__=='__main__':check()
