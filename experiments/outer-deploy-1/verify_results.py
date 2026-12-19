"""Portable independent recomputation from four light shards, raw counts and the assigned roster."""
from pathlib import Path
import json,gzip,csv,sys,hashlib
from collections import Counter
from statistics import mean
import numpy as np
import deploy_check
import boss_pairs
D=Path(__file__).resolve().parent
L=D/'results'
def read(p):
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvs(p):
    with (L/p).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def check_mean(g,k,pairs):
    valid=[(x.get(k),y.get(k)) for x,y in pairs if x.get(k)!=None and y.get(k)!=None]
    n,m,a,d=g
    assert len(valid)==n
    if n:
        v=np.array(valid,dtype=np.float64)
        np.testing.assert_allclose([m,a,d],[*v.mean(0),(v[:,0]-v[:,1]).mean()],atol=1e-11,rtol=0)
    else:assert m==a==d==None
def verify_group(z,pairs):
    counts=Counter((a['win'],b['win']) for a,b in pairs)
    assert (z['both_loss'],z['b_only'],z['a_only'],z['both_win'])==tuple(counts[a,b] for a in range(2) for b in range(2))
    assert z['n']==len(pairs) and z['gain']==counts[1,0]-counts[0,1]
    assert z['a']==counts[1,0]+counts[1,1] and z['b']==counts[0,1]+counts[1,1]
    if pairs:
        d=np.asarray([a['win']-b['win'] for a,b in pairs],dtype=np.int8)
        rng=np.random.default_rng(20261219)
        # Independent draw grouping from the analysis implementation.
        samples=np.concatenate([rng.choice(d,size=(250,len(d))).sum(1) for _ in range(80)])
        np.testing.assert_allclose(z['stats']['bootstrap95_pp'],np.percentile(samples*100/len(d),[2.5,97.5]),atol=1.e-10)
        assert abs(z['stats']['diff_pp']-100*d.mean())<1.e-10
    for name,t in z['metrics'].items():
        if name.startswith('wins_'):
            check_mean(t,name[5:],[(x,y) for x,y in pairs if x['win'] and y['win']])
        else:check_mean(t,name,pairs)
def verify_boss(data,summary):
    assert len(summary['boss'])==12
    for b in summary['boss']:
        p=b['progress']
        a,c=b['pair']
        act=str(b['act'])
        rows=[(v['arms'][a]['boss'].get(act),v['arms'][c]['boss'].get(act),v['split'][a+c]) for v in data]
        h=Counter((bool(x),bool(y)) for x,y,_ in rows)
        assert p['unknown']==0 and p['resolved']==len(rows)
        assert (p['both'],p['only_a'],p['only_b'],p['neither'])==(h[1,1],h[1,0],h[0,1],h[0,0])
        groups={'different':[],'same':[],'diverged':[]}
        for x,y,z in rows:
            if x and y:
                if (x['enemy'],x['level'],x['form'])!=(y['enemy'],y['level'],y['form']):
                    groups['different'].append((x,y))
                else:
                    groups['same'].append((x,y))
                    if z and z[0]<x['step'] and z[0]<y['step']:groups['diverged'].append((x,y))
        for k,g in groups.items():verify_group(b[k],g)
        assert sum(v['arms'][a]['clear'+act]-v['arms'][c]['clear'+act] for v in data)==p['gain']
        plus=sum(x['win'] for x,y,z in rows if x and not y)
        minus=sum(y['win'] for x,y,z in rows if y and not x)
        assert plus==p['only_a_wins'] and minus==p['only_b_wins']
        assert p['gain']==b['same']['gain']+b['different']['gain']+plus-minus
def verify():
    assert __debug__
    boss_pairs.tests()
    lock=read(L/'lock.json')
    for k,h in lock['source'].items():assert sha(D/k)==h,k
    assert read(L/'stop-after-deploy.json')['auto_learn']==False
    matrix=deploy_check.read(L/'results.csv',deploy_check.ARMS)
    starts=deploy_check.read(L/'roster.csv',[])
    summary=read(L/'summary.json')
    assert deploy_check.report(starts,matrix)==summary['pairs']==summary['complete6']
    data=sum([read(L/f'rows-{j}.json.gz') for j in range(4)],[])
    assert len(data)==summary['shared']==lock['n']==512
    ids=[v['seed'] for v in data]
    assert ids==lock['seeds']==list(map(int,starts))==list(map(int,matrix))
    domain=csvs('exclude.csv')
    assert len(domain)==2088 and [int(r['seed']) for r in domain if r['role']=='confirm'][:512]==ids
    for name in ('seed','master','low32','canon'):assert len({r[name] for r in domain})==2088
    assert len({r[k] for r in domain for k in ('seed','low32')})==2*len(domain)
    for row in data:
        assert matrix[str(row['seed'])]==[row['arms'][k]['clear2'] for k in deploy_check.ARMS]
        for v in row['arms'].values():
            for i in ['1','2']:
                e=v['boss'].get(i)
                assert v['clear'+i]==(e['win'] if e else 0)
                if e:
                    assert e['level']==10 and e['damage']==e['hp']-e['finish'] and (e['win'] or e['finish']==0)
                    assert e['revive']==e['fairy']+e['tail'] and e['ratio']==e['hp']/e['cap']
            assert '2' not in v['boss'] or v['clear1']
    for t in summary['arms']:
        arm=t['arm']
        v=[d['arms'][arm] for d in data]
        assert t['act1']==sum(r['clear1'] for r in v)
        assert t['reach2']==sum('2' in r['boss'] for r in v)
        assert t['win2']==sum(r['clear2'] for r in v)
        assert t['menus']==sum(sum(r['reasons'].values()) for r in v)
        assert t['take']==sum(n for r in v for k,n in r['reasons'].items() if k.endswith('/candidate'))
        assert t['menus']>=t['take']>=t['switch']
    verify_boss(data,summary)
    if (L/'receipt.json').exists():
        receipt=read(L/'receipt.json')
        for f,h in receipt['repo'].items():assert sha(D/f)==h,f
    if '--private' in sys.argv:
        from od_tables import projections,reviewed,Y
        from od_identity import verify as verify_chain
        assert verify_chain()==read(Y/'identity.json')
        assert reviewed()==data
        for name,x in projections(data).items():assert (L/name).read_bytes()==x
        assert sha(Y/'closed.json')==receipt['closed']
        close=read(Y/'closed.json')
        assert sha(Y/'inventory.json.gz')==close['index']
        index=read(Y/'inventory.json.gz')
        assert set(index)=={p.relative_to(Y).as_posix() for p in Y.rglob('*') if p.is_file()}-{'inventory.json.gz','closed.json'}
        for k,(n,h) in index.items():
            p=Y/k
            assert p.stat().st_size==n and sha(p)==h,k
    print('OK',len(data),'worlds',len(data)*6,'arms',len(summary['pairs']),'contrasts',len(summary['boss']),'boss comparisons')
if __name__=='__main__':verify()
