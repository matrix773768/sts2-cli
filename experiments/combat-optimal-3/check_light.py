"""Read-only cross-check of menus, ties, duplicate groups and dossier digests."""
from evidence3 import *
def check():
    v=values()
    for p,h in read(K/'review-final.json')['tables'].items():
        assert hashfile(D/p)==h
    loss=defaultdict(lambda:defaultdict(list))
    for r in rows('SAMPLES'):
        for arm in 'PW':
            loss[int(r['i']),int(r['a']),arm][r['root']].append(int(r[arm]))
    means={k:sum(F(sum(y),len(y)) for y in g.values())/len(g) for k,g in loss.items()}
    groups=defaultdict(dict)
    for r in rows('MENU'):
        k=(int(r['i']),int(r['have']),r['menu'])
        o=int(r['option'])
        assert o not in groups[k]
        groups[k][o]=r
    assert len(groups)==35
    matched=Counter()
    for (i,a,m),opts in groups.items():
        assert set(opts)==({0,1,4} if m=='three' else set(range(7)))
        ids={o:(a if o==0 else COMB.index(tuple(sorted([o-1,a-1]))))for o in opts}
        def best(q):return [j for j in sorted(q) if q[j]==min(q.values())]
        q={o:v[i,j] for o,j in ids.items()}
        for o,r in opts.items():
            assert int(r['after'])==ids[o] and F(r['value'])==q[o]
            assert list(map(int,r['best'].split('|')))==best(q)
            assert F(r['next_gap'])==sorted(q.values())[1]-min(q.values())
            assert F(r['regret'])==q[o]-min(q.values())
        for arm in 'PW':
            z={o:means[i,j,arm]for o,j in ids.items()}
            matched[arm,m]+=best(z)==best(q)
            for o,r in opts.items():
                assert abs(float(z[o])-float(r[arm+'_mean']))<1e-12
                assert list(map(int,r[arm+'_best'].split('|')))==best(z)
                assert abs(float(z[o]-z[best(q)[0]])-float(r[arm+'_minus_math_choice']))<1e-12
    by=defaultdict(lambda:[F(0),F(0)])
    for row in rows('OPENING'):
        i,a=int(row['i']),int(row['a'])
        if len(set(COMB[a]))!=1:continue
        ch='HIPRFV'[COMB[a][0]]
        g=by[i,a,row['hand'].count(ch)]
        g[0]+=F(row['joint'])
        g[1]+=F(row['joint'])*F(row['value'])
    sums=defaultdict(F)
    for x in rows('COPIES'):
        i,a,n=int(x['i']),int(x['a']),int(x['seen'])
        p,c=by.pop((i,a,n))
        assert p==F(x['prob']) and c==F(x['contribution'])==p*F(x['conditional'])
        sums[i,a]+=c
    assert not by and all(v[k]==sums[k]for k in sums)
    for row in rows('PAIR'):
        i,a,b,h=map(int,(row['i'],row['a'],row['b'],row['ab']))
        assert F(row['aa_minus_ab'])==v[i,COMB.index((a-1,a-1))]-v[i,h]
        assert F(row['bb_minus_ab'])==v[i,COMB.index((b-1,b-1))]-v[i,h]
    print('menus',len(groups),'matched',matched,'copy groups',len(sums))
if __name__=='__main__':
    assert __debug__
    check()
