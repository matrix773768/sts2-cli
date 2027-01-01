"""Deduplicate by committed word, preserve every unchanged root as zero."""
from lab121 import *
import numpy as np
from frozen121 import ci
from observe121 import Probe,books
ARMS=['Plan','F','C','N','M','H']
def tallies(samples):
    columns=defaultdict(list)
    for v in samples:columns[v['side']].append(v['hp'])
    return [np.mean(columns[i])for i in range(len(columns))]
def differences(q):
    total={}
    for a,b in [('F','Plan'),('M','Plan'),('C','Plan'),('N','Plan'),('H','Plan'),('M','N'),('M','C'),('M','F'),('H','F')]:
        vals=np.array([r['hp'][a]-r['hp'][b]for r in q])
        changed=[r for r in q if r['mapping'][a]!=r['mapping'][b]]
        total[a+'-'+b]=dict(change=len(changed),pnz=[sum(vals>0),sum(vals<0),sum(vals==0)],
           ci=ci(vals,[r['donor']for r in q]),worst=[q[vals.argmin()]['root'],vals.min()],best=[q[vals.argmax()]['root'],vals.max()])
    return total
def run():
    cfg=read(W/'confirm.json');seal=read(W/'choices.json');todo=read(W/'rosters/accept.gz')
    assert digest(W/'rosters/accept.gz')==seal['tickets']
    ids=set();points=[];cost=0.;count=0
    for r in todo:
        root=r['root'];assert root not in ids;ids.add(root)
        assert digest(W/f'decisions/{root}.gz')==seal['proof'][root]
        record=read(W/f'tickets/accept/{root}.gz')
        assert record['r']==r
        items=record['rows']
        assert Counter((x['key'],x['side'])for x in items)==Counter((u,j)for u in r['seeds']for j in range(len(r['actions'])))
        prices=tallies(items)
        hp={a:prices[j]for a,j in r['arms'].items()}
        points.append(dict(root=root,donor=r['donor'],mapping=r['arms'],hp=hp,values=prices))
        cost+=sum(x['seconds']for x in items);count+=len(items)
    assert len(points)==len(cfg['subset'])
    z=differences(points)
    print(count,cost,z,flush=True)
    save(W/'results/tickets.gz',dict(count=count,seconds=cost,pairs=z,roots=points))
def history():
    guard()
    xs=[]
    for i,r,t in read(old.H/'fixed.gz'):
        key=t['root'];v=read(W/f'decisions/{key}.gz');y=read(W/f'offline/{key}.gz')
        assert v['i']==i
        stages={};vals={};seconds={};wall={}
        for a in ARMS:
            z=v['arms'][a];d=z['trace']['f6']['result7']
            assert z['pick']==d['pick']
            stages[a]=[d['initial'],d['base'],d['pick']];seconds[a]=z['first'];wall[a]=z['wall']
            vals[a]=[d['steps'][0]['values'],d['values']]
            err=max(abs(a-b)if a!=b else 0 for a,b in zip(vals[a][0],y[a]['c'],strict=True))
            assert err<=.0002,(key,a,err)
        xs.append(dict(root=key,donor=r['donor'],stages=stages,seconds=seconds,wall=wall,vals=vals))
    summaries={}
    for b in ('Plan','F','N'):
        for a in ARMS:
            if b==a:continue
            m=np.array([p['stages'][a]for p in xs]);n=np.array([p['stages'][b]for p in xs])
            gap=np.array([p['seconds'][a]-p['seconds'][b]for p in xs])
            d=[p['donor']for p in xs]
            summaries[a+'-'+b]=dict(change=(m!=n).sum(0),cost=ci(gap,d))
    results=[];groups=defaultdict(lambda:defaultdict(list))
    for x in read(F/'common/fixed.gz'):
        key=x['root'];y=read(W/f'offline/{key}.gz')
        control=x['picks']['Plan'];conditions=defaultdict(dict)
        for row in read(F/f'proof/fixed/{key}.gz')['rows']:
            j=x['actions'][row['a']];conditions[j][row['key']]=row['hp']
        for j in x['actions']:
            if j==control:continue
            assert len(conditions[j])==16 and set(conditions[j])==set(conditions[control])
            actual=summary=np.mean([hp-conditions[control][u]for u,hp in conditions[j].items()])
            cands=[]
            for level in ('c','values'):
                p=[None if y[a][level][j]is None or y[a][level][control]is None else y[a][level][j]-y[a][level][control]for a in ARMS]
                cands.append(p)
            results.append([key,j,control,actual,cands])
            for level,vec in zip(('before','after'),cands):
                if None in vec:continue
                groups[level][key,x['donor']].append(np.subtract(vec,actual))
                if level=='after':groups['matched'][key,x['donor']].append(np.subtract(cands[0],actual))
    metrics={}
    for level,by in groups.items():
        u=np.stack([np.abs(v).mean(0)for v in by.values()]);donors=[d for k,d in by]
        metrics[level]=dict(roots=len(by),pairs=sum(map(len,by.values())),mae=u.mean(0),
            effects={a+'-'+b:ci(u[:,ARMS.index(a)]-u[:,ARMS.index(b)],donors)for a,b in (('M','N'),('M','F'),('H','F'),('M','Plan'))})
    timing={a:[np.mean([v[key][a]for v in xs])for key in ('seconds','wall')]for a in ARMS}
    save(W/'results/history.gz',dict(actual=xs,changes=summaries,gaps=results,metrics=metrics,timing=timing))
    print(timing,{a:d['change']for a,d in summaries.items()})
    print({a:[x['roots'],x['pairs'],x['mae']]for a,x in metrics.items()})
if __name__=='__main__':globals()[sys.argv[1]]()
