"""Join independently checked upper/lower evidence. No solve and no future
conditions. Never substitute another player's price for the deployed one."""
from ctx8 import *
from collections import Counter
from fractions import Fraction as Q
def load(name):
    with (D/(name+'.csv')).open(encoding='utf8')as f:return list(csv.DictReader(f))
def run():
    preflight()
    base=load('CERTIFICATES');initial=load('OPENINGS');prices=load('EXTRA-PRICE');extra=load('HARD-PRICE')
    rungs=load('TARGETS');step0=read(Z/'stops/primary.gz')
    more={int(x['j']):x for x in prices+extra}
    assert len(more)==len(prices)+len(extra)==29
    cycles=read(Z/'proof/cycle40.gz');assert cycles['status']=='priced'
    assert cycles['witness']==hashfile(Z/'policytrial/cycle40.gz')
    for r in rungs:
        q=read(Z/f"proof/review42-{r['label']}.gz")
        assert q['checked']==r['proof']==hashfile(Z/f"proof/split42-{r['label']}.gz")and q['lower']==r['lower']
    summary=[]
    for t,x,v in zip(base,initial,step0['rows'],strict=True):
        j=int(t['j'])
        assert j==int(x['j'])==v['j']and t['rank']==x['rank']==v['rank']
        low=Q(t['lower']);name='';upper=None;path='';horizon='';worst='';reach='none';suffix=''
        if t['actual']:
            upper=Q(t['actual']);assert upper==Q(x['price'])
            tier=2 if x['retry']else 1
            name=f'primary{tier}';path=f'policytrial/{name}/{j}.gz';reach='bounded'
            p=read(Z/f'proof/{name}/{j}.gz')
            assert p['receipt']==hashfile(Z/path)and Q(p['price'])==upper
        if t['rank']=='29530':
            assert all(Q(r['upper'])==upper and r['rank']==t['rank'] for r in rungs)
            low=max([low]+[Q(r['lower'])for r in rungs])
        if j in more:
            assert upper is None and x['status']in ('seconds','work')
            z=more.pop(j);assert z['rank']==v['rank']and z['prior']==x['status']
            if 'alternative'in z:
                assert t['direct']==z['alternative']
                name='extended41';ref=z['witness'];price=z['price']
            else:
                assert not t['direct']
                name='additional44';ref=z['receipt'];price=z['ev']
                if price:assert read(Z/f'proof/{name}/{j}.gz')['row']['receipt']==ref
            suffix=z['status']
            if ref:
                path=f'policytrial/{name}/{j}.gz';assert ref==hashfile(Z/path)
            if price:upper=Q(price);low=max(low,Q(z['lower']));reach='bounded'
        if path:
            trail=read(Z/path)
            assert trail['key']==v['key'] and trail['arm']==step0['arm']
            if upper is not None:
                assert trail['status']=='complete'and Q(trail['price'])==upper
                worst=trail['worst'];horizon=trail['horizon']
            else:assert trail['status']==suffix
        if t['rank']==cycles['rank']:
            assert upper is None and t['two_pass']=='loop'
            name='cycle40';upper=Q(cycles['ev']);reach='almost_sure';path='policytrial/cycle40.gz'
        label=suffix or x['status']
        down='';gap=''
        if upper is not None:
            assert low<=upper
            down=max([Q()]+[upper-Q(t[k])for k in ('direct','prefix_best')if t[k]])
            gap=upper-low;assert 0<=down<=gap
            label='equal'if not gap else'within'if gap<=2 else'refuted'if down>2 else'wide'
        summary.append(dict(j=j,rank=x['rank'],room=x['room'],donor=x['donor'],old=x['old'],two_pass=x['status'],
            pricing=name,termination=reach,actual=''if upper is None else str(upper),lower=str(low)if x['status']!='finite'else'',
            gap_min=str(down),gap_max=str(gap),status=label,finite_certificate=int(reach=='bounded'and gap<=2),
            worst_payment=worst,horizon=horizon,witness=path,strict=t['direct_standalone']))
    assert not more and len(summary)==256
    for k in ['Normal','Weak','Old','New','All']:
        a=[r for r in summary if k in ('All',r['room'],'Old'if r['old']=='True'else'New')]
        print(k,len(a),sum(t['finite_certificate']for t in a),Counter(t['status']for t in a),
              Counter(t['pricing']for t in a if t['termination']=='bounded'))
    csv8(D/'FINAL-CERT.csv',summary)
if __name__=='__main__':run()
