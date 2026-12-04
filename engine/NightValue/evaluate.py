"""Common-root development and sealed independent trials for the night modules."""

import sys
import time
from collections import Counter, defaultdict
from statistics import mean

from contract import ARCHIVE, ASSET, CONFIRM, OUT, RAW, SPLITS, bindings, freeze_file, read, write
from h_runtime import Runtime, check_real, chunks, p, parallel, roots, search_cost
from reveal_fit import load_predictor
from fv_panel import clustered, comparison, summarize
from night_host import cpu


def runtime(name,definition):
    return Runtime(value_pin=definition['weight'] if name.startswith('V') else None,
                   r_model=load_predictor(definition['weight']) if name.startswith('R') else None,
                   r_threshold=definition['threshold'] if name.startswith('R') else None)


def battle(stage,split,count,policies):
    pairs=roots(split,count)
    parts=[]
    end=ARCHIVE if stage=='hold' else CONFIRM
    for name,definition in policies.items():
        tick=time.perf_counter();spent=cpu()
        rt=runtime(name,definition)
        inner='R' if name.startswith('R') else 'A' if name.startswith('V') else name
        directory=RAW/'battles'/stage/name
        groups=list(enumerate(chunks(pairs,8)))
        def block(item):
            i,z=item
            path=directory/f'{i:04}.json.gz'
            if path.exists():
                receipt=read(path)
                assert receipt['identity']==definition
                return receipt,bindings(path)
            start=time.perf_counter()
            q=[x for x,_ in z]
            raw=rt.run(inner,q)
            duration=time.perf_counter()-start
            begin=time.perf_counter()
            proof=rt.audit(q,raw)
            rows=[]
            for (j,src),w,a in zip(z,raw,proof,strict=True):
                f=check_real(w,a)
                assert f['enc']==src['enc'] and f['entry']==src['entry']
                rows.append(dict(world=j['seed'],offset=len(j['prefix']),floor=j['floor'],room=j['room'],enc=j['enc'],
                    entry=f['entry'],hp=f['hp'],win=f['win'],potions=f['potions'],potions_at_entry=len(f['before'][3]),
                    cost=dict(search_cost(w)),actions=[x[1] for x in f['actions']],prefix=j['prefix'],
                    reveal=[m['step'] for m in w['search_log'] if 'revealed' in m],
                    reveal_witnesses=[dict(step=m['step'],**m['night_score']['reveal_witness'])
                                      for m in w['search_log'] if 'revealed' in m]))
            receipt=dict(rows=rows,identity=definition,arm=name,verified=True,execution_s=duration,audit_s=time.perf_counter()-begin)
            write(path,receipt)
            return receipt,bindings(path)
        records=parallel(block,groups,14,end=end)
        result=[row for block,_ in records for row in block['rows']]
        clock=dict(cpu=cpu()-spent,wall=time.perf_counter()-tick,play_worker_s=sum(b['execution_s'] for b,_ in records),
                   audit_worker_s=sum(b['audit_s'] for b,_ in records))
        index=RAW/'indices'/f'battle-{stage}-{name}-index.json'
        write(index,dict(assets=[f for _,f in records],verified=True,rows=len(result),identity=definition))
        parts.append((name,result,clock,bindings(index)))
        write(OUT/f'battle-{stage}.json',dict(summarize(parts,False),identities=policies))
        print(stage,name,len(result),round(mean(r['hp'] for r in result),4),clock,flush=True)


def definitions(r,v):
    output={'A':{},'O64':{},'O96':{}}
    if r:
        z=read(OUT/f'r-fit-{r}.json')
        assert z['complete']
        selected=z['selected']
        output[f'R{r}']=dict(weight=selected['weight'],threshold=selected['threshold'],step=selected['step'],
                           K=z['identity']['K'],teacher=z['identity']['teacher'])
    if v:
        z=read(OUT/f'v-fit-{v}.json')
        assert z['complete']
        output[f'V{v}']=dict(weight=z['best']['weight'],step=z['best']['step'],teacher='A32')
    return output


def lock(stage):
    dev=read(OUT/f'battle-{stage}.json')
    by={}
    admitted=['A','O64','O96']
    for a in dev['arms']:
        if not a.startswith(('R','V')):continue
        delta=comparison(dev,a,'A')
        # Admission allows a modest positive point estimate with a bounded downside.
        # Independent promotion requires a positive lower bound.
        choices=dev['arms'][a]['strata']['all']['cost'].get('reveals',0)
        passed=(delta['hp']['mean']>=.10 and delta['hp']['ci95'][0]>=-.15 and delta['win']['mean']>=-.01
                and (not a.startswith('R') or choices>=10))
        by[a]=dict(result=delta,passed=passed,reveals=choices)
        if passed:admitted.append(a)
    optional_r=next((v for a,v in dev['identities'].items() if a.startswith('R')),None)
    return freeze_file('confirmation-seal.json',dict(dev=stage,modules={'R':optional_r},outcomes=by,
         arms={a:dev['identities'][a] for a in admitted},battle_worlds=192,act_worlds=1024,
         gate=dict(dev_HP=.10,dev_ci_lower=-.15,win_point=-.01,act_min_HP=.25,act_min_ci=0.),
         source=SPLITS['battle_hold'],act_source=SPLITS['act_hold']))


def hold():
    rule=read(OUT/'confirmation-seal.json')
    if len(rule['arms'])==3:
        freeze_file('hold-skipped.json',dict(reason='No module met its prespecified development gate',
                                            candidates=rule['outcomes']))
        return
    battle('hold','battle_hold',rule['battle_worlds'],rule['arms'])


def acts():
    rule=read(OUT/'confirmation-seal.json')
    if not (OUT/'battle-hold.json').exists():
        freeze_file('acts-decision.json',dict(proceed=False,worlds=rule['act_worlds'],reason='No independent battle challenge'))
        return
    panel=read(OUT/'battle-hold.json')
    good={}
    for a in panel['arms']:
        if a.startswith(('R','V')):
            d=comparison(panel,a,'A')
            if d['hp']['mean']>=.25 and d['hp']['ci95'][0]>0 and d['win']['mean']>=-.01:good[a]=d
    can=good and time.time()<ARCHIVE-25*60
    roots=SPLITS['act_hold'][0]
    decision=freeze_file('acts-decision.json',dict(proceed=bool(can),worlds=rule['act_worlds'],
        signal=good,first=roots,arms=['A','O64',*good] if can else [],headroom=ARCHIVE-time.time()>=25*60))
    if not decision['proceed']:return
    stats=[]
    for a in decision['arms']:
        rt=runtime(a,rule['arms'][a])
        actual='R' if a.startswith('R') else 'A' if a.startswith('V') else a
        directory=RAW/'act'/a
        def block(first):
            pin=directory/f'{first}.json.gz'
            if pin.exists():return read(pin),bindings(pin)
            now=time.perf_counter()
            jobs=[p.full(k,infer=True,extended=True) for k in range(first,first+4)]
            worlds=rt.run(actual,jobs)
            audit=p.tape_audit.verify([p.native.compact(w) for w in worlds],p.AUDIT)
            rows=[]
            for w,r in zip(worlds,audit,strict=True):
                rows.append(dict(world=w['world'],offset=0,win=w['status']=='Boss1Clear',reached=r['boss_hp'] is not None,
                        boss_hp=r['boss_hp'],elite_wins=r['elites'],loss=r['loss'],potions=sum(r['drinks']),status=w['status'],
                        cost=dict(search_cost(w)),tape=w['tape'],settlements=r['settlements']))
            data=dict(rows=rows,seconds=time.perf_counter()-now,verified=True)
            write(pin,data);return data,bindings(pin)
        tick=time.perf_counter();used=cpu()
        files=parallel(block,list(range(roots,roots+decision['worlds'],4)),14,end=ARCHIVE)
        index=RAW/'indices'/f'act-{a}-index.json'
        write(index,dict(assets=[f for _,f in files],verified=True,identity=rule['arms'][a]))
        stats.append((a,[x for d,_ in files for x in d['rows']],dict(wall=time.perf_counter()-tick,cpu=cpu()-used),bindings(index)))
        write(OUT/'acts-hold.json',dict(summarize(stats,True),seal=decision))


def diagnose(stage):
    panel=read(OUT/f'battle-{stage}.json')
    summaries={}
    witnesses={}
    def load(name):
        index=read(ASSET/panel['arms'][name]['artifact']['path'])
        return [row for item in index['assets'] for row in read(ASSET/item['path'])['rows']]
    base=load('A')
    for policy in panel['arms']:
        if not policy.startswith(('R','V')):continue
        actual=load(policy)
        counts=Counter()
        subgroup=defaultdict(list)
        events=Counter()
        for a,b in zip(base,actual,strict=True):
            assert (a['world'],a['offset'],a['entry'])==(b['world'],b['offset'],b['entry'])
            if a['actions']==b['actions']:
                assert (a['hp'],a['win'],a['potions'])==(b['hp'],b['win'],b['potions'])
                counts['equal_tape']+=1
                continue
            difference=b['hp']-a['hp']
            counts['changed_tape']+=1
            counts['changed_hp']+=difference!=0
            counts['lower_hp']+=difference<0
            counts['higher_hp']+=difference>0
            first=next((i for i,(x,y) in enumerate(zip(a['actions'],b['actions'])) if x!=y),
                       min(len(a['actions']),len(b['actions'])))
            w=b.get('reveal_witnesses',[])
            for h in w:events[h['action']['kind']+'/'+h['action']['event']]+=1
            def diagnostic(role):
                subgroup[role].append(dict(world=a['world'],offset=a['offset'],floor=a['floor'],room=a['room'],enc=a['enc'],
                    first_difference=first,gain=difference,HP=[a['hp'],b['hp']],potions=[a['potions'],b['potions']],
                    tape=[a['actions'],b['actions']],prefix=a['prefix'],reveal=w))
            diagnostic(a['room'] if a['room'] in ('Elite','Boss') else 'ordinary')
            if w:
                diagnostic('first_reveal/'+w[0]['action']['kind']+'/'+w[0]['action']['event'])
        summaries[policy]=dict(counts=dict(counts),executed_events=dict(events),
            subgroups={k:clustered([x['world'] for x in rows],[x['gain'] for x in rows]) for k,rows in subgroup.items()})
        witnesses[policy]={k:sorted(rows,key=lambda r:(r['gain'],r['world']))[:5] for k,rows in subgroup.items()}
    raw=RAW/f'diagnosis-{stage}.json.gz';write(raw,witnesses)
    write(OUT/f'diagnosis-{stage}.json',dict(summaries=summaries,raw=bindings(raw),
        scope='Subgroups conditioned on actual changed tapes or a first reveal. Overall same-root policy evidence is in the battle ledger.'))


def main(args):
    phase=args[0]
    if phase=='develop':
        tag,r,v=args[1],int(args[2]),int(args[3])
        battle(tag,'battle_dev',int(args[4]),definitions(r,v))
    elif phase=='seal':
        print(lock(args[1]),flush=True)
    elif phase=='hold':
        hold()
    elif phase=='acts':
        acts()
    elif phase=='diagnose':
        diagnose(args[1])
    else:
        raise ValueError(phase)


if __name__=='__main__':
    main(sys.argv[1:])
