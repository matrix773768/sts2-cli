"""Actual common battle and Act I panels with independent physical replays."""

import itertools
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

from fv_contract import ASSET, HERE, OUT, RAW, RESERVE, bindings, read, write
from fv_runtime import p, roots, simulate
from fv_score import Scorer
from host import cpu_seconds

_paths=list(sys.path)
sys.path.insert(0,str(HERE.parent/'CombatValue'))
from statistics_value import clustered
sys.path[:]=_paths


def _actions(fight):
    return [row[1] for row in fight['actions']]


def verify(jobs,outcomes,proof_engine):
    forced=[]
    for q,w in zip(jobs,outcomes,strict=True):
        f,=w['settled']
        actions=_actions(f)
        for menu in w['search_log']:
            if 'chosen' not in menu:continue
            option=menu['options'][menu['chosen']]
            start=menu['step']
            end=start+len(option['actions'])
            assert actions[start:end]==option['actions'],(q['seed'],start)
            if option['end'].get('terminal'):
                assert end==len(actions) and f['hp']==option['end']['hp']
            else:
                assert [end-1,option['end']] in f['cs'],(q['seed'],end)
        forced.append(dict(q,force=actions,search=False,open=True,detail=False))
    actual=simulate(forced,exe=proof_engine)
    for a,b in zip(outcomes,actual,strict=True):
        pa,=a['settled'];pb,=b['settled']
        assert _actions(pa)==_actions(pb)
        assert all(pa[k]==pb[k] for k in ('hp','win','potions','before','after','cs','enc','entry','deck')),(a['world'],pa['floor'])


def costs(world):
    result=Counter()
    for m in world['search_log']:
        result.update(m['stats'])
        result.update(queries=1,generator_ns=m['generation_ns'],menu_C=m['count'],deployed=int('chosen' in m),
                      zero_menus=int(not m['options']),no_reference=not m['has_reference'])
        if 'predictions' in m:
            stages=m['predictions']['cost']
            result.update(stages)
            if 'probe_C' in stages:
                measured=sum(stages.get(k,0) for k in ('prepare_ns','screen_ns','native_trial_ns','mechanism_projection_ns'))
                assert measured <= m['generation_ns']
                result.update(measured_native_sidecar_ns=measured,
                              generation_excluding_measured_native_sidecar_ns=m['generation_ns']-measured)
    return result


def stats(rows,complete_act):
    n=len(rows)
    totals=sum((Counter(r['cost']) for r in rows),Counter())
    summary=dict(worlds=len({r['world'] for r in rows}),n=n,cost=dict(totals),potions=mean(x['potions'] for x in rows))
    if complete_act:
        bosses=[r for r in rows if r['reached']]
        summary.update(clear=mean(r['win'] for r in rows),reached=mean(r['reached'] for r in rows),
                       conditional=mean(r['win'] for r in bosses) if bosses else None,
                       boss_hp=mean(r['boss_hp'] for r in bosses) if bosses else None,
                       elites=mean(r['elite_wins'] for r in rows),loss=mean(r['loss'] for r in rows),
                       unresolved=sum(r['status'] not in ('Boss1Clear','Death') for r in rows))
    else:
        summary.update(hp=mean(r['hp'] for r in rows),loss=mean(r['entry']-r['hp'] for r in rows),
                       deaths=sum(not r['win'] for r in rows),death_rate=mean(not r['win'] for r in rows))
    return summary


def summarize(data,complete_act):
    arms={}
    keys=[(r['world'],r['offset']) for r in data[0][1]]
    worlds=[w for w,_ in keys]
    by={'all':list(range(len(keys)))}
    if not complete_act:
        for room in ('ordinary','Elite','Boss'):
            by[room]=[i for i,r in enumerate(data[0][1]) if (r['room'] if r['room'] in ('Elite','Boss') else 'ordinary')==room]
        by['no_potion_belt']=[i for i,r in enumerate(data[0][1]) if not r['potions_at_entry']]
    for label,rows,clock,artifact in data:
        assert [(r['world'],r['offset']) for r in rows]==keys
        arms[label]=dict(strata={k:stats([rows[i] for i in ids],complete_act) for k,ids in by.items() if ids},clock=clock,artifact=artifact)
    pairs={}
    for (left,a,*_),(right,b,*_) in itertools.combinations(data,2):
        differences={}
        for k,ids in by.items():
            if not ids:continue
            fields=('win','reached','loss','potions','elite_wins') if complete_act else ('hp','win','potions')
            delta={f:clustered([worlds[i] for i in ids],[float(b[i][f])-float(a[i][f]) for i in ids]) for f in fields}
            subset=[i for i in ids if not complete_act or (a[i]['status'] in ('Boss1Clear','Death') and b[i]['status'] in ('Boss1Clear','Death'))]
            delta.update(rescues=sum(b[i]['win'] and not a[i]['win'] for i in subset),
                         new_deaths=sum(a[i]['win'] and not b[i]['win'] for i in subset))
            if complete_act:
                delta['unresolved_win_bounds']=[mean(b[i]['win']-a[i]['win']-int(a[i]['status'] not in ('Boss1Clear','Death')) for i in ids),
                                                mean(b[i]['win']-a[i]['win']+int(b[i]['status'] not in ('Boss1Clear','Death')) for i in ids)]
            differences[k]=delta
        pairs[right+'-'+left]=differences
    return dict(battles=None if complete_act else len(keys),worlds=len(set(worlds)),complete_act=complete_act,arms=arms,pairs=pairs,all_native=True)


def merge_battle_stages(stages):
    data=[]
    identity=None
    for stage in stages:
        ledger=read(OUT/(stage+'.json'))
        if identity is None:identity=ledger['weights']
        assert ledger['weights']==identity
        for arm,entry in ledger['arms'].items():
            index=read(ASSET/entry['artifact']['path'])
            assert index['verified']
            rows=[]
            for z in index['files']:
                result=read(ASSET/z['path'])
                assert result['verified'] and result['arm']==arm and result['weights']==identity
                rows.extend(result['rows'])
            assert len(rows)==index['rows']
            data.append((arm,rows,entry['clock'],entry['artifact']))
    summary=summarize(data,False)
    assert len(data)==len(summary['arms'])
    write(OUT/'joint-battle.json',dict(summary,weights=identity,merged=list(stages)))


def comparison(panel,trial,base):
    tgt=trial+'-'+base
    if tgt in panel['pairs']:return panel['pairs'][tgt]['all']
    data=panel['pairs'][base+'-'+trial]['all']
    inv=lambda x:dict(x,mean=-x['mean'],ci95=[-x['ci95'][1],-x['ci95'][0]])
    result={k:inv(v) for k,v in data.items() if isinstance(v,dict)}
    result.update(new_deaths=data['rescues'],rescues=data['new_deaths'])
    return result


def battles(stage,entries,arms,weights):
    sc=Scorer(weights)
    author=ASSET/sc.frozen['greedy']['path']
    data=[]
    for arm in arms:
        cpu0=cpu_seconds();t0=time.perf_counter()
        temp=RAW/stage/arm
        units=[(i//8,entries[i:i+8]) for i in range(0,len(entries),8)]
        preexisting=sum((temp/f'{i:04}.json.gz').is_file() for i,_ in units)

        def run(unit):
            idx,items=unit
            path=temp/f'{idx:04}.json.gz'
            if path.exists():return read(path)
            if time.time()>=RESERVE-60:raise RuntimeError('No time for a new battle block')
            q=[j for j,_ in items]
            initial=time.perf_counter()
            results=sc.run(arm,q)
            play=time.perf_counter()-initial
            initial=time.perf_counter()
            verify(q,results,author)
            audit=time.perf_counter()-initial
            rows=[]
            for (job,src),w in zip(items,results,strict=True):
                fight,=w['settled']
                assert (fight['enc'],fight['entry'])==(job['enc'],src['entry'])
                rows.append(dict(world=job['seed'],offset=len(job['prefix']),floor=job['floor'],room=job['room'],
                    enc=job['enc'],entry=fight['entry'],hp=fight['hp'],win=fight['win'],potions=fight['potions'],
                    potions_at_entry=len(fight['before'][3]),exit_potions=len(fight['after'][3]),cost=dict(costs(w)),
                    actions=_actions(fight),archive_prefix=job['prefix'],C=[s for s,_ in fight['cs']]))
            datum=dict(rows=rows,verified=True,play=play,audit=audit,arm=arm,weights=weights,
                       executable=sc.exe['sha256'] if arm in ('C','O48','O64','O96') else sc.frozen['open' if arm in ('A','B') else '12c' if arm=='12C' else 'p10']['sha256'])
            write(path,datum)
            return datum

        with ThreadPoolExecutor(14) as pool:blocks=list(pool.map(run,units))
        assert all(b['verified'] and b['arm']==arm and b['weights']==weights for b in blocks)
        rows=[x for b in blocks for x in b['rows']]
        assert [(x['world'],x['offset']) for x in rows]==[(q['seed'],len(q['prefix'])) for q,_ in entries]
        clock=dict(cpu=cpu_seconds()-cpu0,wall=time.perf_counter()-t0,reused_blocks=preexisting,
                   play_worker_s=sum(b['play'] for b in blocks),audit_worker_s=sum(b['audit'] for b in blocks))
        ix=RAW/stage/(arm+'-index.json')
        write(ix,dict(files=[bindings(temp/f'{i:04}.json.gz') for i,_ in units],verified=True,rows=len(rows),weights=weights))
        data.append((arm,rows,clock,bindings(ix)))
        write(OUT/(stage+'.json'),dict(summarize(data,False),weights=weights))
        print(stage,arm,len(rows),mean(r['hp'] for r in rows),clock,flush=True)


def acts(stage,arm,first,n,sc,weights):
    proof=p.AUDIT
    parts=[]
    cpu=cpu_seconds();start=time.perf_counter()
    temp=RAW/stage/arm

    def batch(initial):
        path=temp/f'{initial}.json.gz'
        if path.exists():return read(path)
        if time.time()>=RESERVE-60:raise RuntimeError('No time for a new Act I block')
        jobs=[p.full(i,infer=True,extended=True) for i in range(initial,min(first+n,initial+4))]
        t0=time.perf_counter()
        actual=sc.run(arm,jobs)
        t1=time.perf_counter()
        audit=p.tape_audit.verify([p.native.compact(w) for w in actual],proof)
        t2=time.perf_counter()
        out=[]
        for w,record in zip(actual,audit,strict=True):
            f=w['settled']
            out.append(dict(world=w['world'],offset=0,win=w['status']=='Boss1Clear',reached=record['boss_hp'] is not None,
                            boss_hp=record['boss_hp'],elite_wins=record['elites'],loss=record['loss'],status=w['status'],
                            potions=sum(record['drinks']),drinks=record['drinks'],cost=dict(costs(w)),
                            physical=w['tape'],replay_hash=record['hash'],settlements=record['settlements']))
        result=dict(rows=out,play=t1-t0,audit=t2-t1,verified=True,arm=arm,weights=weights)
        write(path,result)
        return result

    starts=list(range(first,first+n,4))
    reused=sum((temp/f'{i}.json.gz').is_file() for i in starts)
    with ThreadPoolExecutor(16) as pool:parts=list(pool.map(batch,starts))
    rows=[r for block in parts for r in block['rows']]
    assert len(rows)==n and all(z['verified'] and z['weights']==weights for z in parts)
    clock=dict(cpu=cpu_seconds()-cpu,wall=time.perf_counter()-start,reused_blocks=reused,
               play_worker_s=sum(b['play'] for b in parts),audit_worker_s=sum(b['audit'] for b in parts))
    idx=RAW/stage/(arm+'-index.json')
    write(idx,dict(files=[bindings(temp/f'{i}.json.gz') for i in starts],verified=True,rows=n,weights=weights))
    return arm,rows,clock,bindings(idx)


def act_panel(stage,arms,weights,first,n):
    sc=Scorer(weights)
    data=[]
    for arm in arms:
        data.append(acts(stage,arm,first,n,sc,weights))
        write(OUT/(stage+'.json'),dict(summarize(data,True),weights=weights))
        print(stage,arm,n,data[-1][2],flush=True)
