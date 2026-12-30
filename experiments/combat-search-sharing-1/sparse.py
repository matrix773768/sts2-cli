"""Withhold shallow observations as well as deep continuation labels.
Each fold asks for 12 public probes out of a 48-stratum integration grid."""
from tickets import *
from revealss import decode
from statistics import mean
from bisect import bisect_left
def bins(a):
    rows=a['rows']
    if not a['full']:
        ids=[j for j,x in enumerate(rows)for _ in range(round(x[2]*48))]
        assert len(ids)==48
        return ids
    return [bisect_left([r[1]for r in rows],(k+.47125)/48.)for k in range(48)]
def focus(a,k):
    return sorted(set(bins(a)[k::4]))
def predict(series,name):
    jobs={}
    path=OUT/'restricted'/name
    assert not (path/'commit.json').is_file()
    with remote('sparseworker.py')as ask:
        for f in sorted((OUT/'grid'/series).glob('*.gz')):
            out=path/f.name
            x=read(f)
            if x['group']=='held':assert (OUT/'freeze.json').exists()
            arms=x['data']['arms']
            if len(arms)!=2:continue
            if out.exists():
                assert read(out)['hash']==digest(f)
                jobs[f.stem]=digest(out);continue
            predictions=[]
            for t in range(4):
                sel=[focus(a,t)for a in arms]
                paid=[[redact(a)[i]for i in ids]for a,ids in zip(arms,sel)]
                for method,n in [('uniform',3),('value',3),('design',3),('uniform',4),('uniform',6)]:
                    ids=ask(dict(arms=paid,method=method,n=n))
                    assert len(ids)==2
                    residual=[]
                    for j,side in enumerate(ids):
                        assert len(set(side))==len(side)<=n and all(0<=q<len(sel[j])for q in side)
                        items=[arms[j]['rows'][sel[j][q]][4]for q in side]
                        assert not any(a['end']for a in items)
                        residual.append([a['deep']-a['base']for a in items])
                    predictions.append([t,method,n,sel,ids,residual,ask(residual)])
            write(out,orjson.dumps(dict(hash=digest(f),views=predictions)))
            jobs[f.stem]=digest(out)
    assert jobs
    info(len(jobs),save(f'restricted/{name}/commit.json',dict(at=now(),series=series,files=jobs,
        broker=digest(__file__),worker=digest(HOME/'sparseworker.py'),common=digest(HOME/'predictss.py'))))
def score(name):
    path=OUT/'restricted'/name
    receipt=read(path/'commit.json')
    rows=[]
    for key,sha256 in receipt['files'].items():
        f=path/(key+'.gz')
        assert digest(f)==sha256
        v=read(f)
        obs=OUT/'grid'/receipt['series']/f.name
        assert digest(obs)==v['hash']
        x=read(obs);r=x['r']
        arms=x['data']['arms'];whole=all(a['full']for a in arms)
        def cost(b):return b['via']+b['deep']
        integral=[sum(w*cost(b)for w,p,b in decode(a))for a in arms]
        exact=integral[0]-integral[1]
        cells=list(map(bins,arms))
        for t,sm,n,sels,ids,ys,out in v['views']:
            test=[];pseen=[];pdeep=[];gdeep=[];duplicates=[];shallow_ns=[];probe_ns=[];lookups=0
            for j,a in enumerate(arms):
                chosen=sels[j]
                assert chosen==focus(a,t)
                b=[a['rows'][q][4]for q in chosen]
                assert ys[j]==[b[i]['deep']-b[i]['base']for i in ids[j]]
                lookups+=len(ids[j])
                terminal=[q for q in b if q['end']]
                tab=decode(dict(rows=[a['rows'][q]for q in chosen],full=False))
                assert abs(sum(w*(z['base']+z['via'])for w,p,z in tab)-out[j][0])<1e-7
                pseen.append(sum(p for w,p,z in tab))
                pdeep.append(sum(tab[q][1]for q in ids[j]))
                gdeep.append(sum(tab[q][0]-tab[q][1]for q in ids[j]))
                shallow_ns.append(sum(q.get('times',[0])[0]for q in b))
                probe_ns.append(sum(sum(b[i]['times'][1:])for i in ids[j]))
                # For a closed law score against its true expectation. Otherwise
                # use the other 36 strata, including any repeated public results.
                hidden=[q for z,q in enumerate(cells[j])if z%4!=t]
                assert len(hidden)==36
                duplicates.append(sum(q in chosen for q in hidden)/36.)
                test.append(integral[j]if a['full']else mean(cost(a['rows'][q][4])for q in hidden))
            shallow=out[0][0]-out[1][0];goal=test[0]-test[1]
            def regret(pred,y):
                if abs(y)<1e-8:return 0.
                return max(0.,-y if pred>1e-8 else y)
            for label in out[0][1]:
                est=shallow+out[0][1][label]-out[1][1][label]
                err=regret(est,goal);all_err=regret(est,exact)
                rows.append(dict(donor=r['donor'],key=key,cell=r['cell'],rotation=t,width=n,method=label,
                    select=sm,closed=int(whole),goal=goal,full=exact,base=shallow,estimate=est,
                    observed=mean(pseen),physical=mean(pdeep),proxy=mean(gdeep),repeated=mean(duplicates),
                    abs=abs(est-goal),regret=err,miss=int(err>1e-8),g=regret(shallow,goal)-err,
                    abs48=abs(est-exact),regret48=all_err,miss48=int(all_err>1e-8),
                    probes=lookups,public=sum(shallow_ns)/1e6,ms=sum(probe_ns)/1e6))
    save(f'score/{name}-sparse.gz',orjson.dumps(dict(commit=digest(path/'commit.json'),rows=rows)))
    for label in out[0][1]:
        a=[q for q in rows if q['width']==3 and q['select']=='uniform'and q['method']==label]
        print(label,len(a),*(round(mean(x[k]for x in a),4)for k in ['abs','miss','regret','abs48','miss48','regret48']))
if __name__=='__main__':
    if sys.argv[1]=='predict':predict(*sys.argv[2:])
    elif sys.argv[1]=='score':score(*sys.argv[2:])
    else:raise ValueError(sys.argv[1])
