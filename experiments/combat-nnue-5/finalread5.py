"""Last independent checks against public prefixes, original sources and raw ranking tickets."""
from env5 import *
import math
def boundary():
    sys.path.insert(1,str(HOME.parent/'combat-solve-8'))
    import gates8
    p=gates8.Probe('g3')
    rows=[]
    try:
        for v,r in zip(get('boundary.gz'),tab('BOUNDARY.csv'),strict=True):
            q=v['q']
            x,y=p(seed=q['seed'],prefix=q['actions'],init=True,actions=v['end']['path'])
            assert x['detail'][v['end']['path'][0]]=='EndTurn'
            assert y['board']['round']==2
            assert int(r['math'])==sum(max(0,t-u)for t,u in y['paid'])==v['end']['y'][0][2]
            assert int(r['energy'])==y['board']['energy']
            assert y['paid'][:len(v['end']['paid'])]==v['end']['paid']
            rows.append(dict(split=r['split'],i=r['i'],enc=r['enc'],payment=y['paid'],energy=y['board']['energy']))
    finally:p.close()
    table('ALIGNED.csv',rows)
    return len(rows)
def receipts():
    from statistics import fmean
    q=get('quotes/summary.gz')
    checks=Counter();sample={}
    for v in q['stats']:
        sample[v['split'],int(v['act']>0),v['root'],v['model']]=v
    for split in ['transfer','review']:
        for act,k in enumerate(['math','native']):
            part=k+'-'+split
            m=get(f'data/{part}/x.gz')['meta']
            d=get(f'quotes/{part}.gz')['pred']
            base=0
            for j,r in enumerate(m):
                g=r[-1];size=len(g[0][5]);half=size//2
                target=[[a[1]+t+(128*a[6][l]if act else 0)for l,t in enumerate(a[5])] for a in g]
                ref=[]
                for lo in (0,half):
                    ref.append(min(range(len(g)),key=lambda m:sum(target[m][lo:lo+half])))
                for name,z in d.items():
                    model=sample[split,act,j,name]
                    def price(i):
                        p,risk=z[base+i];a=g[i]
                        return a[1]+p+128*(a[4]+risk)
                    i=min(range(len(g)),key=price)
                    assert i==model['pick']
                    x=fmean(target[i][u]-target[ref[int(u<half)]][u] for u in range(size))
                    assert abs(x-model['regret'])<1.e-6
                    checks['repriced']+=1
                base+=len(g);checks[k]+=len(g)
    assert checks['math']==3765 and checks['native']==1756
    return checks
def history():
    seen={};matches=[]
    root=ROOT/'docs/combat-tree-2-night'
    with (root/'MATRON-MENUS.csv').open(encoding='utf-8-sig')as fp:
        for r in csv.DictReader(fp):
            if r['turn']!='1' or r['arm']!='Leaf':continue
            seen[r['path']]=[float(r['exact']),float(r['max_win'])]
    for r in tab('HISTORY.csv'):
        if r['key']=='59_7':
            exact,best=seen[r['path']]
            matches.append(dict(model=r['model'],j=r['j'],path=r['path'],picked=r['chosen'],exact=exact,optimal=best))
    assert len(matches)==55
    table('RARE.csv',matches)
    return sum(r['exact']==r['optimal']and r['picked']=='1'for r in matches)
def run():
    guard();check_v2()
    assert get('admission/comparePilot.gz')==get('admission/pilot.gz')
    lock=get('lock.json')
    for name,h in lock['integrity'].items():assert digest(OUT/name)==h
    for name,h in lock['code'].items():
        if name!='job.py':assert digest(HOME/name)==h
    for name,h in lock['trained'].items():
        assert digest(OUT/f'weights/{name}/model.bin')==h
        assert get(f'cold/cpu1/{name}.json')['negative']
    hist=get('upstream.json')
    for n,h in hist.items():assert digest(ROOT.parent/n)==h,n
    old=get(Z/'closed.json')['private']
    for n in ['duel-point/Open.gz','duel-open/48_7-Open.gz','south/59_7-Press.gz','v52/experiment.rs','v52/build.json']:
        assert digest(Z/n)==old[n][1],n
    lab=boundary()
    v=receipts()
    result=dict(checked=len(hist),lock=digest(OUT/'lock.json'),date=now(),g3=lab,ranking=v,rare=history())
    print(result);save('final-read.json',result)
if __name__=='__main__':run()
