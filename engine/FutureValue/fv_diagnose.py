"""Frozen-menu comparison, native-sidecar parity and historical mechanism witnesses."""

import itertools
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from statistics import mean

import numpy as np
import torch

from fv_contract import ASSET, EXE, OLD_CASES, ORIGIN, OUT, RAW, REPO, bindings, read, sha, write
from fv_data import content_without_time, unpack
from fv_model import Inventory, collate_context, encode_context, residual_state_rows
from fv_score import Scorer
from fv_panel import clustered, verify
from fv_runtime import engine_stamp, p, roots, simulate


def parallel(fn,values,chunk=8,workers=12):
    blocks=[values[i:i+chunk] for i in range(0,len(values),chunk)]
    if not blocks:return []
    with ThreadPoolExecutor(min(workers,len(blocks))) as pool:
        return [r for part in pool.map(fn,blocks) for r in part]


def first_action(world):
    return world['rows'][0]['native']


def gate():
    sc=Scorer()
    board_cases=roots('gate',20)
    selected={}
    for q,f in board_cases:selected.setdefault(q['seed'],(q,f))
    q0=[q for q,_ in selected.values()]
    counters=Counter()

    def parity(js):
        a=sc.run('A',js)
        z=sc.run('Z',js)
        verify(js,z,ASSET/sc.frozen['greedy']['path'])
        result=[]
        for q,x,y in zip(js,a,z,strict=True):
            assert x['settled']==y['settled'],q['seed']
            assert len(x['search_log'])==len(y['search_log'])
            for m,n in zip(x['search_log'],y['search_log'],strict=True):
                assert all(m[k]==n[k] for k in ('options','has_reference','stats','prefixes'))
                assert m.get('chosen')==n.get('chosen') and m.get('score_only')==n.get('score_only')
                if 'predictions' in m:
                    assert m['predictions']['values']['A']==n['predictions']['values']['Z']
                result.append(dict(world=q['seed'],step=m['step'],candidates=len(m['options']),
                                   scored='predictions' in m,terminal=sum(bool(o['end'].get('terminal')) for o in m['options'])))
        return result

    parity_tapes=parallel(parity,q0,4)
    samples=[]
    for q,f in board_cases[::max(1,len(board_cases)//70)][:70]:
        physical=[a[1] for a in f['actions']]
        offset=min(4,len(physical)-1)
        samples.extend([dict(q,one_step=True,detail=True),dict(q,prefix=q['prefix']+physical[:offset],one_step=True,detail=True)])
    unique={(q['seed'],tuple(q['prefix'])):q for q in samples}
    samples=list(unique.values())

    def challenge(js):
        variants=[dict(j,private_challenge=mode) for j in js for mode in ('base','order','rng')]
        results=sc.run('Z',variants,collect=True)
        exposed=[]
        for i,q in enumerate(js):
            x,y,z=results[3*i:3*i+3]
            assert first_action(x)==first_action(y)==first_action(z)
            logs=[w['search_log'][0] for w in (x,y,z)]
            for name in ('options','prefixes','stats','has_reference'):
                assert logs[0][name]==logs[1][name]==logs[2][name],(q['seed'],name)
            if 'predictions' not in logs[0]:
                exposed.append(dict(world=q['seed'],count=0))
                continue
            views=[m['predictions']['query'] for m in logs]
            def remove_times(q):
                return dict(q,future_packets=[content_without_time(p) if p is not None else None for p in q['future_packets']])
            assert remove_times(views[0])==remove_times(views[1])==remove_times(views[2]),q['seed']
            exposed.append(dict(world=q['seed'],count=len(views[0]['c_menu']),q=q,packet=views[0]))
        return exposed

    shadow=parallel(challenge,samples,4)
    tasks=[]
    for root in shadow:
        if not root.get('packet'):continue
        q=root['q']
        options=root['packet']['c_menu']
        states=root['packet']['future_packets']
        for option,event in zip(options,states,strict=True):
            if event is not None:
                job=dict(q,one_step=False,detail=False,force=option['actions'],open=True,search=False,future_history=True)
                tasks.append((job,option,event))
                break

    def check_context(group):
        actual=simulate([x[0] for x in group])
        rows=[]
        for (q,o,event),w in zip(group,actual,strict=True):
            f,=w['settled']
            chosen=o['actions'];assert chosen==[a[1] for a in f['actions']][:len(chosen)]
            i=next(k for k,(step,b) in enumerate(f['cs']) if step+1==len(chosen) and b==o['end'])
            realized=w['future_history'][i]
            assert content_without_time(realized)==content_without_time(event),(q['seed'],len(q['prefix']),'speculative vs realized')
            former=encode_context(o['end'],event);latter=encode_context(f['cs'][i][1],realized)
            assert all(np.array_equal(getattr(former,key),getattr(latter,key)) for key in ('cards','actions','enemy','groups','origins','globals'))
            rows.append(dict(world=q['seed'],prefix=q['prefix'],route=chosen,board=o['end'],packet=realized))
        return rows

    proven=parallel(check_context,tasks,8)
    assert proven and parity_tapes and any(x['count'] for x in shadow)
    caveats=dict(using='native realized prefix vs speculative C, same public packet and identical feature arrays',no_legacy_interpolation=True)
    trace=RAW/'engineering-witnesses.json.gz'
    write(trace,dict(parity=parity_tapes,perturb=shadow,training_deployment=proven,copy_isolation=True))
    write(OUT/'engineering.json',dict(passed=True,native=engine_stamp(),full_battles=len(q0),parity_queries=len(parity_tapes),
         hidden_roots=len(shadow),hidden_scored_roots=sum(r['count']>0 for r in shadow),
         hidden_candidate_count=sum(r['count'] for r in shadow),identical_reached_packets=len(proven),
         raw=bindings(trace),contract=caveats))


@torch.inference_mode()
def encoder_gate():
    fixture=read(ASSET/read(OUT/'engineering.json')['raw']['path'])
    weights={k:v['weight'] for k,v in read(OUT/'train-4096.json')['selected'].items()}
    sc=Scorer(weights)
    checked=0
    max_diff={'A':0.,'B':0.,'C':0.}
    for sample in fixture['perturb']:
        if not sample.get('packet'):continue
        q=sample['packet']
        served,_=sc.scores(q,('A','B','C'))
        live=[i for i,option in enumerate(q['c_menu']) if not option['end'].get('terminal')]
        if not live:continue
        inv=Inventory()
        boards=[q['c_menu'][i]['end'] for i in live]
        ids=[residual_state_rows(board,q['deck'],inv) for board in boards]
        indices=np.zeros((len(ids),max(map(len,ids))),np.int32)
        for k,row in enumerate(ids):indices[k,:len(row)]=row
        table=torch.as_tensor(np.asarray(inv.table,np.float32))
        groups=1+max(len(b['enemies']) for b in boards)
        tensor=torch.from_numpy(indices)
        a=torch.tensor([b['hp'] for b in boards])-sc.base.model(table,tensor,groups)
        expected={'A':a}
        for arm,model in sc.nets.items():
            context=collate_context([encode_context(b,q['future_packets'][i] if arm=='C' else None)
                                     for b,i in zip(boards,live,strict=True)])
            expected[arm]=a+model(table,tensor,groups,*(torch.from_numpy(x) for x in context))
        for arm in expected:
            v=expected[arm].numpy()
            got=np.asarray([served[arm][i] for i in live])
            max_diff[arm]=max(max_diff[arm],float(np.max(np.abs(v-got))))
        for i,option in enumerate(q['c_menu']):
            board=option['end']
            if board.get('terminal'):
                assert all(x[i]==board['hp'] for x in served.values())
        checked+=len(live)
    assert checked and max(max_diff.values())<1e-4
    write(OUT/'encoder-gate.json',dict(passed=True,live_C=checked,max_numeric_diff=max_diff,
          smoke_weights=weights,scope='independent Inventory encoding and serving encoding, exact real terminal passthrough'))


def candidate_roots(entries):
    grouped=defaultdict(list)
    for q,f in entries:grouped[q['seed']].append((q,f))
    js=[]
    for seed,choices in grouped.items():
        q,f=choices[seed%len(choices)]
        tape=[a[1] for a in f['actions']]
        # Both encounter entry and a prespecified later physical decision. Never group by model scores.
        for offset in sorted({0,min(len(tape)-1,3+(seed%3))}):
            js.append(dict(q,prefix=q['prefix']+tape[:offset],one_step=True,detail=True))
    return js


def candidate_panel(entries,weights,tag='candidate-rank'):
    sc=Scorer(weights)
    jobs=candidate_roots(entries)
    def menus(batch):return sc.run('C',batch,collect=True,all_arms=('A','B','C'))
    worlds=parallel(menus,jobs,8)
    menu_rows=[]
    audit=[]
    for q,w in zip(jobs,worlds,strict=True):
        m,=w['search_log']
        if 'predictions' not in m:continue
        preds=m['predictions']
        assert len(m['options'])>=2
        packets=preds['query']['future_packets']
        rows=[]
        for i,(o,packet) in enumerate(zip(m['options'],packets,strict=True)):
            job=dict(q,one_step=False,detail=False,search=False,open=True,force=o['actions'])
            rows.append(dict(tape=o['actions'],endpoint=o['end'],future=packet,
                             scores={k:v[i] for k,v in preds['values'].items()}))
            audit.append((len(menu_rows),i,job))
        menu_rows.append(dict(world=q['seed'],floor=q['floor'],prefix=q['prefix'],reference=m['has_reference'],
                              picks=preds['selected'],actual_first=first_action(w),rows=rows))

    def continuations(work):
        inputs=[q for _,_,q in work]
        output=simulate(inputs,exe=ASSET/sc.frozen['greedy']['path'])
        return [w['settled'][0] for w in output]

    for (m,k,q),f in zip(audit,parallel(continuations,audit,12,16),strict=True):
        row=menu_rows[m]['rows'][k]
        tape=row['tape'];board=row['endpoint']
        assert [x[1] for x in f['actions']][:len(tape)]==tape
        if board.get('terminal'):
            assert len(tape)==len(f['actions']) and f['hp']==board['hp']
        else:
            assert [len(tape)-1,board] in f['cs'],(q['seed'],tape)
        row.update(hp=f['hp'],win=f['win'],potions=f['potions'],continuation=[a[1] for a in f['actions']][len(tape):])
    archive=RAW/(tag+'-tapes.json.gz')
    write(archive,menu_rows)
    subsets={'all':menu_rows,'deployable':[r for r in menu_rows if r['reference']]}
    for name, predicate in {
        'known_top':lambda e:bool(e.get('guaranteed_top')),
        'lethal_trial':lambda e:any(a.get('effect') and any(d['alive_change']<0 for d in a['effect']['enemies'])
                                   for g in e['groups'] for a in g['actions']),
        'missing_setup':lambda e:bool(e.get('missing')),
    }.items():
        subsets[name]=[m for m in menu_rows if any(r['future'] and predicate(r['future']) for r in m['rows'])]
    panel=dict(roots=len(jobs),menus=len(menu_rows),deployed=sum(r['reference'] for r in menu_rows),
               trajectories=len(audit),worlds=len({r['world'] for r in menu_rows}),all_verified=True,raw=bindings(archive),
               labels='one independent physical U5313 continuation per route, retrospective diagnostics only',
               strata={k:rank_scores(rows) for k,rows in subsets.items()})
    write(OUT/(tag+'.json'),panel)


def rank_scores(menus):
    errors=defaultdict(list)
    gaps=defaultdict(list)
    signs=defaultdict(list)
    picks=defaultdict(list)
    pair_worlds=[]
    sign_worlds=[]
    tallies={arm:Counter() for arm in ('A','B','C')}
    for r in menus:
        rows=r['rows'];hp=[x['hp'] for x in rows]
        for i,j in itertools.combinations(range(len(rows)),2):
            pair_worlds.append(r['world'])
            if hp[i]!=hp[j]:sign_worlds.append(r['world'])
        valid=[v for v,o in zip(hp,rows,strict=True) if not o['endpoint'].get('terminal') or o['endpoint']['hp']>0] or hp
        for arm,c in tallies.items():
            v=[r['scores'][arm] for r in rows]
            errors[arm].extend(z-y for z,y in zip(v,hp,strict=True))
            pick=r['picks'][arm]
            base=r['picks']['A']
            picks[arm].append(hp[pick])
            if pick!=base:
                c['changed']+=1
                c['better']+=hp[pick]>hp[base]
                c['worse']+=hp[pick]<hp[base]
                c['changed_hp']+=hp[pick]-hp[base]
            c['regret']+=max(valid)-hp[pick]
            for i,j in itertools.combinations(range(len(rows)),2):
                delta=hp[i]-hp[j];pred=v[i]-v[j]
                gaps[arm].append(abs(delta-pred))
                if delta!=0:
                    signs[arm].append(1. if pred*delta>0 else .5 if pred==0 else 0.)
    metrics={}
    for arm,c in tallies.items():
        vals=np.asarray(errors[arm],float)
        metrics[arm]=dict(n=len(vals),mae=float(np.abs(vals).mean()) if len(vals) else None,
                          gap_mae=mean(gaps[arm]) if gaps[arm] else None,ranking=mean(signs[arm]) if signs[arm] else None,
                          non_tied_pairs=len(signs[arm]),regret=c['regret']/max(1,len(menus)),changed=c['changed'],
                          changed_better=c['better'],changed_worse=c['worse'],
                          changed_same=c['changed']-c['better']-c['worse'],
                          mean_changed_HP=c['changed_hp']/c['changed'] if c['changed'] else None)
    pairs={}
    gap_pairs={}
    sign_pairs={}
    if menus:
        for a,b in (('A','B'),('A','C'),('B','C')):
            key=b+'-'+a
            pairs[key]=clustered([r['world'] for r in menus],[z-y for y,z in zip(picks[a],picks[b],strict=True)])
            if pair_worlds:
                gap_pairs[key]=clustered(pair_worlds,[z-y for y,z in zip(gaps[a],gaps[b],strict=True)])
            if sign_worlds:
                sign_pairs[key]=clustered(sign_worlds,[z-y for y,z in zip(signs[a],signs[b],strict=True)])
    return dict(menus=len(menus),metrics=metrics,realized_pick_hp_difference=pairs,gap_mae_difference=gap_pairs,
                pairwise_sign_accuracy_difference=sign_pairs)


def history(weights, tag='historical-case'):
    source=read(OLD_CASES)
    j=next(r for r in read(REPO/'experiments/m1-rep-10a1/fight-entries.json') if r['floor']==7)
    template=p.full(j['seed'],task='C',pct=0,act=1,floor=7,room=j['room'],enc=j['enc'],boss=0,open=True,measure_prefix=True)
    jobs=[dict(template,prefix=m['prefix'],force=m['physical'],future_history=True) for m in source]
    outputs=parallel(lambda q:simulate(q),jobs,8)
    sc=Scorer(weights)
    rows=[]
    for m,w in zip(source,outputs,strict=True):
        f,=w['settled'];(step,board)=f['cs'][0]
        assert step==len(m['physical'])-1 and board==m['board'] and f['hp']==m['terminal_hp']
        event=w['future_history'][0]
        values,_=sc.scores(dict(c_menu=[dict(end=board)],deck=m['deck'],future_packets=[event]),('A','B','C'))
        rows.append(dict(turn=m['turn'],plan=m['plan'],actual=f['hp'],scores={k:v[0] for k,v in values.items()},
                         board=board,packet=event,actions=m['physical']))
    archive=RAW/(tag+'-tapes.json.gz')
    write(archive,rows)
    write(OUT/(tag+'.json'),dict(seed=j['seed'],encounter=j['enc'],verified=True,role='mechanism diagnosis, no selection',
        raw=bindings(archive),rows=[{k:v for k,v in r.items() if k not in ('board','packet','actions')} for r in rows]))
