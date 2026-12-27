"""Final arithmetic comparison. Read each capacity run and cold receipt. Keep
the optional first-prefix variants and unbounded-length witness distinct."""
from ctx8 import *
from fractions import Fraction as F
from collections import Counter,defaultdict
from statistics import median
from math import ceil
def rows(name):
    with (D/(name+'.csv')).open(encoding='utf8')as f:return list(csv.DictReader(f))
def quant(v):
    if not v:return []
    q=sorted(v);return [median(q),q[ceil(.95*len(q))-1],max(q)]
def status(value,low,high):
    if value is None:return 'unpriced'
    if value==low:return 'equal'
    if value-low<=2:return 'within'
    if value-high>2:return 'refuted'
    return 'wide'
def run(levels):
    preflight();proof=read(Z/f'proof/strict-primary-{levels}.gz')
    strict=rows('STRICT-OPEN');prices=rows('OPENINGS')
    cycle=read(Z/'proof/cycle40.gz')
    assert cycle['status']=='priced'and cycle['rank']=='17065'
    alt=defaultdict(list)
    for r in rows('FORKS'):
        if r['receipt']:assert r['receipt']==hashfile(Z/f"policytrial/forks39/{r['j']}-{r['i']}.gz")
        if r['status']=='complete':alt[int(r['j'])].append(r)
    ports=defaultdict(list);byid=defaultdict(list)
    for t in proof['steps']:
        k=t['level'];j=t['j'];file=Z/f'duel/primary/{k}/{j}.gz'
        assert t['run']==hashfile(file)
        q=read(file)
        assert t['time_ns']==q['total']and q['level']==k and q['j']==j
        prior=byid[j][-1]if byid[j]else None
        assert k==len(byid[j])
        assert (prior is None or prior['upper']is None or F(prior['upper'])-F(prior['lower'])>2)
        old=None if prior is None else prior['upper']
        if t['audit']is None:assert old==t['upper']
        else:
            hi=F(t['audit']['ev'])
            assert hi<=F(q['hi'],q['unit'])and F(q['lo'],q['unit'])<=hi
            assert min([hi]+([F(old)]if old else []))==F(t['upper'])
        assert F(t['lower'])==max(F(q['lo'],q['unit']),F(prior['lower'])if prior else F())
        byid[j].append(t)
        ports[k].append(dict(first=int(old is None and t['upper']is not None),
            hits=int(t['upper']is not None and F(t['upper'])-F(t['lower'])<=2),visited=q['visited'],edges=q['checked'],
            outcomes=q['outcomes'],cut=q['cutoff'],cycles=q['cycles'],nodes=q['count'],ns=q['elapsed'],
            check_ns=t['audit']['read_ns']if t['audit']else 0))
    costs=[]
    for k,v in sorted(ports.items()):
        ns=[r['ns'] for r in v];m,p,hi=quant(ns)
        cost=dict(tier=k+1,tried=len(v),median_ns=m,p95_ns=p,max_ns=hi)
        cost.update({name:sum(r[name]for r in v)for name in v[0]});costs.append(cost)
    out=[]
    for j,(x,y)in enumerate(zip(strict,prices,strict=True),1):
        assert j==int(x['j'])==int(y['j']) and x['rank']==y['rank']
        assert len(byid[j])==int(x['tiers'])
        r=F(y['price'])if y['price']else None
        low=max(F(x['lo']or 0),F(y['lower']or 0))
        price=F(x['ev'])if x['ev']else None
        if byid[j]:
            last=byid[j][-1]
            assert (last['upper']or'')==x['ev'] and last['lower']==x['lo']
        else:assert y['status']=='finite'
        challengers=alt[j]
        assert all(F(a['live_cost'])==r and F(a['price'])>=low for a in challengers)
        altprice=min((F(a['price'])for a in challengers),default=None)
        upper=min((t for t in [r,price,altprice]if t is not None),default=None)
        if upper is not None:assert low<=upper
        mark=status(r,low,upper)
        supplement=F(cycle['ev'])if x['rank']==cycle['rank']else None
        if supplement is not None:assert r is None and y['status']=='loop'and low<=supplement
        result=dict(j=j,rank=x['rank'],room=x['room'],old=x['old'],lower=str(low),actual=y['price'],two_pass=y['status'],
                    actual_with_all_evidence=mark,regret_min=''if r is None else str(r-upper),
                    regret_max=''if r is None else str(r-low),direct=x['ev'],direct_standalone=x['status'],
                    direct_with_all_evidence=status(price,low,upper),prefix_best=''if altprice is None else str(altprice),
                    best_witness=''if upper is None else str(upper),exists=int(upper is not None and upper-low<=2),
                    extra_cycle_price=''if supplement is None else str(supplement),
                    extra_cycle_gap=''if supplement is None else str(supplement-low))
        out.append(result)
    assert len(out)==256
    csv8(D/'CERTIFICATES.csv',out);csv8(D/'COST-LADDER.csv',costs)
    for k in ('Normal','Weak','Old','New','All'):
        subset=[r for r in out if k in (r['room'],'Old'if r['old']=='True'else'New','All')]
        print(k,len(subset),Counter(r['actual_with_all_evidence']for r in subset),Counter(r['direct_standalone']for r in subset),
              sum(r['exists']for r in subset))
    print('first target',quant([int(t['first_ns'])for t in strict if t['first_ns']]),quant([int(t['target_ns'])for t in strict if t['target_ns']]))
    print('refuted',[(t['rank'],float(F(t['regret_min'])),float(F(t['regret_max']))) for t in out if t['actual_with_all_evidence']=='refuted'])
if __name__=='__main__':run(int(sys.argv[1]))
