"""Second computation on frozen held inputs. Independent summation and cluster weighting."""
from pathlib import Path
import numpy as np,orjson,gzip,hashlib,time,sys,collections
src=Path(__file__).resolve().parent
w=next(d for d in src.parents if (d/'sts2-assets').exists())
root=w/'sts2-assets/experiment-logs/combat-kernel-2/run01'
def obj(path):
    b=path.read_bytes()
    return orjson.loads(gzip.decompress(b)if path.suffix=='.gz'else b)
def check(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def confirm(write):
    t=time.perf_counter();lock=obj(root/'lock.json')
    assert check(root/'lock.json')==(root/'lock.sha').read_text().strip()
    assert all(check(root/f)==h for f,h in lock['evidence'].items())
    assert all(check(src/f)==h for f,h in lock['code'].items())
    assert check(w/'sts2-assets'/lock['binary']['path'])==lock['binary']['sha256']
    p=root/'held';main=lock['active_arms_and_single_primary_candidate']['main']
    arms=lock['arms'].split(',');n=lock['n'];cfg=obj(p/'start.json');end=obj(p/'done.json')
    assert end['start']==check(p/'start.json')and cfg['at']>=lock['at']
    assert cfg['version']==lock['binary'] and cfg['rounds']==1 and cfg['arms']==arms
    assert cfg['n']==n and cfg['workers']==lock['workers'] and cfg['role']=='hold'
    held=obj(root/'hold.gz')[:n]
    dev=set(lock['dev_and_held_donors_aliases_and_exposure']['development']['dev'])
    donors=sorted({v['world_key']for v in held});assert donors==lock['dev_and_held_donors_aliases_and_exposure']['held']
    assert not dev.intersection(donors) and len(set(int(m)&0xffffffff for m in donors+list(dev)))==len(donors)+len(dev)
    assert set(donors)==set(end['files'])
    grouped=collections.defaultdict(list)
    for i,r in enumerate(held):grouped[r['world_key']].append(i)
    pairs=[];counts=collections.Counter();p95=[];times=collections.defaultdict(list)
    for m in donors:
        shard=p/'parts'/f'{m}.gz';assert check(shard)==end['files'][m]
        records=obj(shard);assert records['start']==end['start']
        indices=records['rows'];assert [i for i,h in indices]==grouped[m]
        pair=np.zeros((len(arms),2),dtype=np.int64)
        for i,h in indices:
            f=p/'data'/f'{i}.gz';assert check(f)==h
            data=obj(f);assert data['r']==held[i]and data['i']==i
            assert sorted(z[1]for z in data['trials'])==sorted(arms)
            base=next(z[3]for z in data['trials']if z[1]=='RC')
            for rep,a,clock,y in data['trials']:
                b=y['world'];assert y['verification']=='FULL'and y['verified']and not rep
                assert y['seed']==base['seed']and b['audit_root_public']==base['world']['audit_root_public']
                assert b['settled'][0]['enc']==held[i]['enc']and not b['por']['counts'][0]
                if a!='P':
                    for k in ('tape','settled','ov_end'):assert b[k]==base['world'][k]
                    for u,v in zip(b['search_log'],base['world']['search_log'],strict=True):
                        for key in ('options','scores','prefixes','stats','actor','baseline_binding'):assert u.get(key)==v.get(key)
                counts[a]+=1
                pair[arms.index(a)]+=[y['policy_ns'],sum(q['proposer'][0]for q in b['search_log'])]
                times[a].append(y['policy_ns'])
        pairs.append(pair)
    assert all(counts[a]==n for a in arms)
    samples=np.asarray(pairs);whole=samples.sum(0)
    rng=np.random.Generator(np.random.PCG64(25122502))
    weights=np.stack([np.bincount(rng.choice(len(donors),size=len(donors),replace=True),minlength=len(donors))for _ in range(5000)])
    totals=(weights@samples.reshape(len(donors),-1)).reshape(5000,len(arms),2)
    ratios=totals[:,arms.index(main),0]/totals[:,arms.index('RC'),0]
    lo,hi=np.quantile(ratios,[.025,.975])
    primary=whole[arms.index(main),0]/whole[arms.index('RC'),0]
    recorded=obj(p/'review.json');assert recorded['done']==check(p/'done.json')and not recorded['unresolved']
    for a,(cpu,proposal)in zip(arms,whole):
        assert [cpu,proposal]==[recorded['stats']['all'][a][k][0]for k in ('cpu','proposal')]
        assert np.quantile(times[a],.95)==recorded['stats']['all'][a]['cpu'][2]
    assert [primary,lo,hi]==[x[0]for x in recorded['intervals'][main+'/RC'][:3]]
    results=dict(arm=main,point=float(primary),ci=[float(lo),float(hi)],confirmed=bool(hi<1),totals=dict(zip(arms,whole.tolist())),review=check(p/'review.json'),decision=check(root/'lock.json'),groups=len(donors),reader=check(Path(__file__)))
    print(results,round(time.perf_counter()-t,2))
    if write:
        assert not (root/'closed.json').exists()
        with (root/'confirmed.json').open('xb')as f:f.write(orjson.dumps(results))
    else:assert results==obj(root/'confirmed.json')
if __name__=='__main__':confirm(sys.argv[1:]==['write'])
