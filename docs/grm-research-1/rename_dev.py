"""Follow-up on the role of interface order. No access to main challenge or official weights."""
from equiv import *
R0=D/'renamed'
def wordmap(q,permutation):
    return Question(*[permutation[i] if i!=-1 else -1 for i in q[:3]],*q[3:])
def recode(seq,p):return tuple(2+p[k-2]if 2<=k<=19 else k for k in seq)
def interchange(seed):
    r=np.random.default_rng(8251031+seed)
    p=r.permutation(12).tolist();a=r.permutation(18).tolist()
    return dict(terms=[p,list(range(18))],columns=[list(range(12)),a],joint=[p,a])
def trial():
    check();e=js('equiv-account.json')
    dev=pool_rows(visible('development'));z=visible('training')
    mask=np.array([name.startswith(('early|','late|'))for name,j,q,w,y in dev])
    assert mask.sum()==2448
    order=Counter(q[0]<q[1]for _,q,w,y,c in z if q[3]==1)
    assert order=={True:1056}
    assert not (X/'freeze.json').exists()
    metrics=[];pack={}
    for seed in SEEDS:
        for rate in (0,50):
            src=Q/key(seed,rate)/'teacher.gz'
            assert fh(src)==e['parts'][key(seed,rate)]['examples']
            cases=unpack(src)
            batch=bind.subset([(j,q,w[3],code)for j,q,w,y,code in z],seed,12288,0)
            for kind,(p,a)in interchange(seed).items():
                inv=[a.index(j)for j in range(18)]
                trainrows=[(wordmap(z[i][1],p),z[i][2][3],recode(cases[i],a))for i in batch]
                assert all(recode(t[2],inv)==tuple(cases[j])for j,t in zip(batch,trainrows))
                obs=[(wordmap(q,p),w[3])for _,_,q,w,y in dev]
                for arm in METHODS:
                    start=time.perf_counter()
                    m=train(trainrows,arm)
                    tapes,count=predict(Honest(m).generate,obs)
                    normalized=[recode(t,inv)for t in tapes]
                    results=[run(c,w)for c,(_,_,q,w,y)in zip(normalized,dev)]
                    ok=np.array([v[:2]==(row[-1],0)for v,row in zip(results,dev)])
                    bad=np.array([v.status!=0 for v in results])
                    file=f'{seed}-{rate}-{kind}-{arm}.gz'
                    pack[file]=put(R0/file,dict(p=p,a=a,model=m,codes=tapes,meter=results))
                    metrics.append(dict(seed=seed,rate=rate,mapping=kind,training=arm,n=len(cases),keys=len(m['keys']),conflict=m['conflict'],correct=ok[mask].sum(),invalid=bad[mask].sum(),total=mask.sum(),full=ok.sum(),physical=sum(count),seconds=time.perf_counter()-start))
                print(now(),seed,rate,kind,[int(r['correct'])for r in metrics[-3:]],flush=True)
                safety()
                if left()<6800 or (X/'PAUSE').exists():raise InterruptedError()
    print(put('rename-account.json',dict(input=fh('equiv-account.json'),identity=fh('rename-lock.json'),digests=pack,summary=table('rename-summary',metrics))))
def verify():
    from audit_exam import replay
    solution=js('rename-account.json');details=readtab('rename-summary')
    assert solution['summary']==fh('tables/rename-summary.csv')
    assert solution['input']==fh('equiv-account.json')and solution['identity']==fh('rename-lock.json')
    questions=pool_rows(visible('development'))
    parts={};records=[];contrasts=[];count=0;nodes=0
    for r in details:
        fn='{seed}-{rate}-{mapping}-{training}.gz'.format(**r);f=R0/fn
        assert fh(f)==solution['digests'][fn]
        data=unpack(f)
        voc=data['p'];order=data['a']
        assert sorted(voc)==list(range(12))and sorted(order)==list(range(18))
        seen={};checks=[];full=[];inc=0
        for ops,outcome,(grp,j,q,w,y)in zip(data['codes'],data['meter'],questions,strict=True):
            # Run unmodified policy code on a column-permuted copy of the world.
            changed=[tuple(v[order.index(i)]for i in range(18))for v in w[-1]]
            z=replay(ops,w[:-1]+[changed])
            assert list(z[:6])==outcome[:6]and z[7]==outcome[7]
            names=tuple(voc[a]if a>=0 else -1 for a in q[:3])
            k=names+tuple(q[3:])+(w[3]if ops[:1]==[LOOK]else -1,)
            assert seen.setdefault(k,ops)==ops
            ok=z[:2]==(y,0)
            full.append(ok)
            if grp.startswith(('early|','late|')):
                checks.append(ok);inc+=int(z[1]!=0)
            count+=1;nodes+=z[2]
        assert sum(checks)==int(r['correct'])and inc==int(r['invalid'])and sum(full)==int(r['full'])
        parts[r['seed'],r['rate'],r['mapping'],r['training']]=np.array(checks,int)
    for (s,rate,kind,arm),v in parts.items():
        if arm!='roles':continue
        for other in ('leaves','tree'):
            d=v-parts[s,rate,kind,other]
            contrasts.append(dict(seed=s,rate=rate,mapping=kind,other=other,change=d.mean(),gain=(d>0).sum(),loss=(d<0).sum()))
    assert count==90*3408
    print(put('rename-verified.json',dict(proof=fh('rename-account.json'),answers=count,steps=nodes,summary=table('rename-contrasts',contrasts))))
if __name__=='__main__':
    mode=sys.argv[1]
    with job('rename-'+mode):
        if mode=='plan':
            print(put('rename-lock.json',dict(at=now(),source=fh('rename_dev.py'),prior=fh('equiv-verified.json'),main='joint, 50, roles vs tree',seeds=SEEDS)))
        else:
            assert js('rename-lock.json')['source']==fh('rename_dev.py')and js('rename-lock.json')['prior']==fh('equiv-verified.json')
            {'run':trial,'verify':verify}[mode]()
