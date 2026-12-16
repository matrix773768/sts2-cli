"""Independent replay of the post-read marginal diagnostic. Standard library only.
Read primary keys and terminal HP directly, without report or policy functions.
"""
from collections import defaultdict
from itertools import product
from pathlib import Path
from statistics import fmean
import csv,gzip,json

OUT=Path(__file__).resolve().parent/'results'
def load(name):
    with gzip.open(OUT/(name+'.json.gz'),'rt',encoding='utf8') as f:return json.load(f)
def tab(name):
    with (OUT/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def cube(g,roots):
    out={}
    for b in load('observations-'+g)['blocks']:
        name,enemy,h=b['key']
        if h!=3 or not b['audit']['ok']:continue
        paths={}
        for shard in b['shards']:
            task=shard['task']
            for row in shard['rows']:
                m=tuple(task['moves'][row['a']])
                assert row['start']==roots[name]['start']['max']
                assert row['k'] not in paths.setdefault(m,{})
                paths[m][row['k']]=row['end']
        assert len(paths)==84 and all(set(t)==set(range(8)) for t in paths.values())
        out[name,enemy]={m:[d[i] for i in range(8)] for m,d in paths.items()}
    return out

def lock(src,k):
    # Maximize remaining HP. Score all 64 paths by summing three pools of
    # 16*k terminal observations, without using the held-out fold.
    ends={m:sum(v[:k]) for m,v in src.items()}
    leaves=list(product(range(4),repeat=3))
    pooled={m:sum(ends[p]*sum(a==b for a,b in zip(p,m)) for p in leaves) for m in leaves}
    greedy=()
    for _ in range(3):
        greedy=max([greedy+(i,) for i in range(4)],key=ends.get)
    return max(leaves,key=pooled.get),max(leaves,key=ends.get),greedy
def check():
    roots=load('held')['roots']['db']
    tables={g:cube(g,roots) for g in ('A','B')}
    assert set(tables['A'])==set(tables['B']) and len(tables['A'])==48
    stats=defaultdict(lambda:defaultdict(list));paths={}
    for r in tab('margins'):
        u=r['id'];q=(u,r['enemy']);k=int(r['k']);g=r['discovery']
        test={'A':'B','B':'A'}[g]
        assert r['test']==test
        h=tuple(t['history'] for t in roots[u]['menus'])
        m,x,greedy=lock(tables[g][q],k)
        assert [list(m),list(x),list(greedy)]==[json.loads(r[t]) for t in ('M','X','G')]
        assert (q,k,g) not in paths
        paths[q,k,g]=m
        target=tables[test][q]
        for ref,action in [('history',h),('G',greedy),('X',x)]:
            hp=fmean(target[m])-fmean(target[action])
            risk=(target[m].count(0)-target[action].count(0))/8
            field='X_vs_M' if ref=='X' else 'M_vs_'+ref
            assert hp==float(r[field])*(-1 if ref=='X' else 1)
            stats[k,ref][roots[u]['seed']].append((hp,risk,int(m!=action)))
    assert len(paths)==384
    for r in tab('margin_summary'):
        if r['scope']!='all' or r['test']!='both':continue
        if r['metric'] not in ('M_vs_history','M_vs_G','X_vs_M'):continue
        k=int(r['k']);ref='X' if r['metric']=='X_vs_M' else r['metric'][5:]
        worlds=stats[k,ref]
        assert len(worlds)==24 and all(len(rows)==4 for rows in worlds.values())
        gain,risk,changed=[fmean(fmean(v[j] for v in rows) for rows in worlds.values()) for j in range(3)]
        assert abs(gain-float(r['delta'])*(-1 if ref=='X' else 1))<1.e-8
        same=sum(paths[q,k,'A']==paths[q,k,'B'] for q in tables['A'])
        print(k,'M vs',ref,'HP saved',round(gain,6),'death pp',round(risk*100,4),
              'changed',round(changed,4),'M identical',same,'/48')
if __name__=='__main__':check()
