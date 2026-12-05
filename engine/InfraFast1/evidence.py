"""Reconcile each timed production experience, every paired score, and per-phase telemetry."""
import gzip
import itertools
from collections import Counter
from functools import lru_cache
import orjson

from fast1_paths import ARMS, OUT, PANEL, RAW, save, sha


def read(path):
    payload=path.read_bytes()
    return orjson.loads(gzip.decompress(payload) if path.suffix=='.gz' else payload)


def quantile(xs, fraction):
    xs=sorted(xs)
    t=(len(xs)-1)*fraction
    lo=int(t)
    return xs[lo]+(t-lo)*(xs[min(len(xs)-1,lo+1)]-xs[lo])


@lru_cache(maxsize=4)
def acceptance(mode):
    if mode!='optimized':
        # The reference menu/rank/tie and transition counts are functions of
        # these exact canonical bytes; their semantic checks run once per process.
        reference=acceptance('optimized')
        for arm in ARMS:
            for seed in PANEL:
                pair=[RAW/'acceptance'/arm/m/f'{seed}.json.gz' for m in ('original',mode)]
                a,b=[p.read_bytes() for p in pair]
                if a!=b:
                    assert gzip.decompress(a)==gzip.decompress(b),(arm,seed,mode)
        return reference
    by={}
    for arm in ARMS:
        tally=Counter()
        sizes=Counter()
        for seed in PANEL:
            pair=[RAW/'acceptance'/arm/m/f'{seed}.json.gz' for m in ('original',mode)]
            a,b=[p.read_bytes() for p in pair]
            raw=gzip.decompress(a)
            if a!=b:
                assert raw==gzip.decompress(b),(arm,seed)
            data=orjson.loads(raw)
            opts=[q for q,ans in data['input'] if 'c_menu' in q]
            scored=[m for m in data['menus'] if 'chosen' in m or 'score_only' in m]
            tally.update(worlds=1,decisions=len(data['tape']),queries=len(data['menus']),
                         fights=len(data['settled']),scored=len(scored),transitions=data['summary']['transitions'])
            for m,q,values in zip(scored,opts,data['scores'],strict=True):
                assert q['c_menu']==m['options']
                ends=[o['end'] for o in m['options']]
                eligible=[i for i,b in enumerate(ends) if not b.get('terminal') or b['hp']>0] or list(range(len(ends)))
                ranked=sorted(eligible,key=values.__getitem__,reverse=True)
                assert m.get('chosen',m.get('score_only'))==ranked[0]
                tally.update(scores=len(values),eligible_pairs=len(eligible)*(len(eligible)-1)//2,
                             tied_pairs=sum(values[i]==values[j] for i,j in itertools.combinations(eligible,2)),
                             deployed=int('chosen' in m))
            sizes.update(m['count'] for m in data['menus'])
        by[arm]=dict(counts=tally,menu_sizes=sizes)
    return by


def sensors():
    return [r for path in (OUT/'jobs').glob('*.json') for r in read(path)['samples']]


def resources(trials, samples):
    result=[]
    for q in trials:
        exact=[s for s in samples if q['start']<=s['epoch']<=q['end']]
        gpu=[g for s in exact for g in s['gpus'] or []]
        cpu=[]
        for a,b in zip(exact,exact[1:]):
            idle=b['system_cpu'][0]-a['system_cpu'][0]
            total=b['system_cpu'][1]-a['system_cpu'][1]
            if total>0:
                cpu.append(100*(1-idle/total))
        result.append(dict(start=q['start'],stop=q['end'],samples=len(exact),system_cpu_pct=cpu,
            system_available_ram_mb=[s['ram_mb'] for s in exact],gpu_pct=[g['utilization_pct'] for g in gpu],
            gpu_used_mb=[g['used_mb'] for g in gpu],peak_job_commit_mb=q['peak_job_mb']))
    return result


def summarize(batches):
    rows=[r for b in batches for r in b['rows']]
    wall=sum(b['wall'] for b in batches)
    cpu=sum(b['cpu'] for b in batches)
    total=Counter()
    for r in rows:
        total.update(r['clock'])
    fights=sum(r['identity']['fights'] for r in rows)
    clears=sum(r['identity']['status']=='Boss1Clear' for r in rows)
    return dict(worlds=len(rows),fights=fights,clears=clears,worlds_s=len(rows)/wall,
                fights_s=fights/wall,clears_s=clears/wall,cpu_fight=cpu/fights,cpu_world=cpu/len(rows),
                wall=wall,cpu=cpu,p50=quantile([r['seconds'] for r in rows],.5),
                p95=quantile([r['seconds'] for r in rows],.95),job_cpu_pct=cpu/wall/16*100,
                repeats=[len(b['rows'])/b['wall'] for b in batches],clock=total)


def curves(phase, modes, samples):
    summary={}
    reference={}
    checks=Counter()
    for arm in ARMS:
        for lanes in (1,8,16):
            for mode in modes:
                batches=[[],[]]
                for rep in (0,1):
                    path=OUT/f'{phase}-{arm}-{lanes}-{mode}-{rep}-{len(PANEL)}.json'
                    record=read(path)
                    for ix,b in enumerate(record['batches']):
                        assert sorted(r['seed'] for r in b['rows'])==PANEL and b['cold']==(ix==0)
                        batches[ix].append(b)
                        for r in b['rows']:
                            seed=r['seed']
                            packet=RAW/'experience'/path.stem/f'pass-{ix}'/f'{seed}.json.gz'
                            assert packet.stat().st_size==r['clock']['archive_bytes']
                            h=sha(packet)
                            key=(arm,seed)
                            if key not in reference:
                                assert mode=='original'
                                reference[key]=(h,packet)
                                assert read(packet)['identity']==r['identity']
                            elif h!=reference[key][0]:
                                assert read(packet)==read(reference[key][1]),(key,path.stem)
                                checks['byte_different_equal_content']+=1
                            checks['complete_experiences']+=1
                summary[f'{arm}/{lanes}/{mode}']={tag:dict(summarize(bs),sensors=resources(bs,samples))
                        for tag,bs in zip(('cold','warm'),batches)}
    return dict(summary=summary,experience_checks=checks)


def collect(reuse=False):
    samples=sorted(sensors(),key=lambda x:x['epoch'])
    phases={'formal':curves('formal',['original','optimized'],samples)}
    accepted={'optimized':acceptance('optimized')}
    if reuse:
        phases['reuse']=curves('reuse',['original','warm-proof'],samples)
        accepted['warm-proof']=acceptance('warm-proof')
    result=dict(phases=phases,accepted=accepted)
    save(OUT/'verified-curves.json',result)
    return result
