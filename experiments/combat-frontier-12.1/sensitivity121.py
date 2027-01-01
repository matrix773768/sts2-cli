"""Predeclared depth sensitivity and historical order dependence."""
from reader121 import *
from readpay121 import menu,solve
def levels():
    guard();rows0=[];stats=Counter()
    with closing(Probe('pr3'))as pr:
        for p in sorted((W/'paid').glob('*/*.gz')):
            v=read(p)
            if v['status']=='absent':continue
            r=v['r'];raw=[]
            for depth in (1,2,3):
                matrix=[];sizes=[]
                for s in v['sides']:
                    x=pr(r['id'],r['prefix']+s['side'],depth=depth,pay=True,fork=[r['step'],v['key']],trace=True)
                    assert x['nodes'][0]['b']==s['d']['b']
                    t=menu(x,s['uid'])
                    sizes.append([len(x['nodes']),t['holes'],t['cap']])
                    matrix.extend(solve(t,d)for d in v['d'])
                if depth==2:
                    assert [m[0]for m in matrix]==[m[0]for m in v['result']]
                    if v['status']=='complete':assert [m[1]for m in matrix]==v['cost']
                if all(m[0]=='proved'for m in matrix):
                    stats[str(depth)+' complete']+=1
                    if v['status']=='complete' and any(m[1]!=c for m,c in zip(matrix,v['cost'])):stats[str(depth)+' changed']+=1
                stats[str(depth)+' capped']+=any(y[2]for y in sizes)
                raw.append([depth,sizes,matrix])
            rows0.append([r['root'],v['d'],raw])
            if len(rows0)%20==0:guard(False)
    print(len(rows0),stats)
    save(V/'audit/depth.gz',dict(rows=rows0,stats=stats))
def original():
    guard();stats=Counter();results={}
    for g,n in [('train',144),('dev',52)]:
        history={r['root']:r for r in read(F/f'p4_{g}.gz')}
        assert len(history)==n
        for p in sorted((F/f'pairs/{g}').glob('*')):
            data=read(p);r=data['r'];k=p.stem;check=history[k]
            assert check['a']==r['actions']and r['donor']==check['donor']
            moments=[];verified=[]
            for j in range(2):
                vals=[]
                for col in data['z']:
                    if col['side']!=j or col['world']==0:continue
                    tree=col['nodes'];target=r['target'];opts=[]
                    if col['arrived'] and tree:
                        es=tree[0]['b']['enemies']
                        if es and alive(es[0]) and es[0]['kind']==target:
                            for i,elem in enumerate(tree):
                                if not elem.get('b')or elem['b']['choice']:continue
                                v=elem['b'];z=v['enemies']
                                if not z or z[0]['kind']!=target or es[0]['hp']-max(0,z[0]['hp'])<6:continue
                                hops=0
                                while i:
                                    y=tree[i];i=y['p'];hops+=tree[i]['m'][y['a']].startswith('PlayCard')
                                if hops<=2:opts.append(v['block'])
                    amt=max(opts,default=None);vals.append(amt)
                    audit=check['trials'][j][1][len(vals)-1]
                    assert audit[:4]==[col['world'],col['key'],col['arrived'],amt],(k,audit,amt)
                assert len(vals)==8
                moments.append([sum(x**i for x in vals if x is not None)/8 for i in range(3)])
                verified.append(vals)
            assert np.allclose(np.subtract(*moments),check['delta'])
            stats[g]+=1;results[k]=[g,verified,moments]
    legacy=read(W/'frozen/prefix.gz')['rows'];by=defaultdict(list)
    for root,threshold,w,inc,d,c,mode in legacy:
        if threshold is not None:by[root,mode].append([threshold,w,inc,d,c])
    for (root,k),choices in by.items():
        stats[k+' first0']+=choices[0][0]==0
        stats[k+' different']+=choices[-1]!=choices[0]
        if k=='rectangle':
            stats['allZero']+=not any(c[0]for c in choices[0][-1])
            stats['anyNonzero']+=any(any(c[0]for c in q[-1])for q in choices)
            stats['block5']+=any(q[0]==5 for q in choices)
    print(stats,flush=True)
    save(V/'audit/historical.gz',dict(samples=results,stats=stats))
if __name__=='__main__':globals()[sys.argv[1]]()
