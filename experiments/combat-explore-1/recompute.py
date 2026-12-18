"""Lightweight reanalysis from the anonymous paired tables. Only NumPy is required."""
from pathlib import Path
import csv,json
from collections import defaultdict
import numpy as np
RESULTS=Path(__file__).parent/'results'
WEIGHT='26121803-W40-TD'
SEEDS=[str(s) for s in (26121881,26121882,26121883)]
def table1(k):
    with (RESULTS/k).open(encoding='utf8') as f:return list(csv.DictReader(f))
def equal(a,b):
    assert np.allclose(a,b,rtol=0,atol=2.e-12),(a,b)
def summarize(dist,target):
    assert len(dist)==20000
    equal(np.quantile(dist,[.025,.975]),[target['lo'],target['hi']])
def single(rows,result):
    n=result['origins'];m=result['comparisons']
    orders=defaultdict(dict)
    for row in rows:
        i=int(row['origin']);z=orders[i,row['room']]
        assert row['name'] not in z
        z[row['name']]=row
    assert n==len(set(i for i,g in orders)) and len(rows)==result['solo']
    assert list(sorted({i for i,g in orders}))==list(range(n))
    rng=np.random.default_rng(26121891)
    draws=rng.integers(0,n,(20000,n))
    targets=['E-G','E-W','G-N','N-W','G-W','E-N','common']
    for label in targets:
        expected=result['all10'] if label=='common' else m[label]
        left,_,right='E-G' if label=='common' else label
        ls=[WEIGHT if left=='W' else left+i for i in SEEDS]
        rs=[WEIGHT if right=='W' else right+i for i in SEEDS]
        hp=[];win=[];res=[];dist=[];side=[];n_total=0
        for g in ('Elite','Boss'):
            mask=np.zeros(n,np.int32)
            gains=np.zeros((n,3),np.int32);saves=np.zeros_like(gains)
            for i in range(n):
                a=orders.get((i,g),{})
                if not all(v in a for v in ls+rs) or (label=='common' and len(a)<10):continue
                for j,(l,r) in enumerate(zip(ls,rs)):
                    gains[i,j]=int(a[l]['hp'])-int(a[r]['hp'])
                    saves[i,j]=int(a[l]['win'])-int(a[r]['win'])
                mask[i]=1
            n_total+=int(mask.sum());n_present=int(mask.sum());assert expected['per'][g]==n_present
            each=gains.sum(0)/n_present
            side.append(each)
            assert int(np.count_nonzero(saves==1))==expected['paired'][g]['rescue']
            assert int(np.count_nonzero(saves==-1))==expected['paired'][g]['loss']
            hp.append(gains.sum()/(3*n_present));win.append(saves.sum()/(3*n_present))
            equal(hp[-1],expected['rooms'][g]['mean'])
            denom=3*mask[draws].sum(axis=1)
            values=gains.sum(axis=1)[draws].sum(axis=1)/denom
            res.append(values);dist.append(saves.sum(axis=1)[draws].sum(axis=1)/denom)
            summarize(values,expected['rooms'][g])
        assert n_total==expected['eligible']
        equal(np.mean(hp),expected['hp']['mean']);equal(np.mean(win),expected['win']['mean'])
        each=np.mean(side,0);equal(each,expected['seed_means'])
        equal([(sum(each)-e)/2 for e in each],expected['omission'])
        summarize(np.mean(res,0),expected['hp']);summarize(np.mean(dist,0),expected['win'])
    return m['E-G']['hp']
def worlds(rows,result):
    d=defaultdict(dict)
    for r in rows:d[int(r['origin'])][r['name']]=r
    assert len(d)==result['complete']
    m={'W':WEIGHT,'G':'G26121881','E':'E26121881'}
    draws=np.random.default_rng(26121892).integers(len(d),size=(20000,len(d)))
    for key,values in result['differences'].items():
        l,h,r=key
        for metric in ('act1','reached','boss','clear','hp','max','gold','potions','drinks','battles','deck'):
            x=np.array([int(d[i][m[l]][metric])-int(d[i][m[r]][metric]) for i in sorted(d)])
            equal(x.mean(),values[metric]['mean'])
            summarize(x[draws].mean(axis=1),values[metric])
            if metric=='clear':assert (x==1).sum()==values['saved'] and (x==-1).sum()==values['lost']
    return {a:sum(int(x[a]['clear']) for x in d.values()) for a in m.values()}
def main():
    result=json.loads((RESULTS/'scores.json').read_text(encoding='utf8'))
    hp=single(table1('solo.csv'),result)
    clear=worlds(table1('journeys.csv'),result['natural'])
    print('independent E-G',hp,'two-act clear',clear)
    return dict(hp=hp,clear=clear)
if __name__=='__main__':main()
