"""Compare L0, selective P10 probes and actual conditional next C on old diagnostic roots."""

import sys
import time
from collections import Counter, defaultdict
from statistics import mean

from contract import ASSET, OUT, RAW, REPO, bindings, read, sha, write
from h_runtime import Runtime, chunks, exchange, parallel, salt
from fv_panel import clustered
from fv_score import choose
from revised_probe import ProbeJudge
from night_host import cpu


def study_data():
    info=read(REPO/'experiments/m1-rep-12g/labels-dev.json')
    archive=ASSET/info['index']['path']
    assert sha(archive)==info['index']['sha256']
    i=read(archive)
    out=[r for f in i['assets'] for r in read(ASSET/f['path'])['menus'] if r['label_valid']]
    return out[:i['limit']],i['primary']


def observed(a,b):
    def meanings(c):
        w=c['packet']
        if not w:return dict(coverage=False)
        setup=w.get('setup') or {}
        lethal={(g['card']['kind'],act['target'],z['slot']) for g in w['groups'] for act in g['actions']
                if act.get('effect') for z in act['effect']['enemies'] if z['alive_change']<0}
        prob={(g['card']['kind'],g['card']['level'],g['card']['cost']):g['prob'] for g in w['groups']}
        known=tuple((g['card']['kind'],g['top'],g['retained'],g['bottom']) for g in w['groups']
                    if g['top'] or g['retained'] or g['bottom'])
        return dict(coverage=bool(setup),lethal=lethal,prob=prob,known=known,
                    prepared=tuple(setup.get('player',[])),draw=w.get('draw'))
    x,y=meanings(a),meanings(b)
    if a['board'].get('terminal') or b['board'].get('terminal') or not x['coverage'] or not y['coverage']:
        return []
    labels=[]
    if (x['lethal'] or y['lethal']) and x['lethal']!=y['lethal']:labels.append('lethal')
    if x['known']!=y['known']:labels.append('known_or_retained')
    if any(abs(x['prob'][k]-y['prob'][k])>=.2 for k in x['prob'].keys()&y['prob'].keys()):
        labels.append('availability')
    if x['draw']!=y['draw'] or x['prepared'][1:3]!=y['prepared'][1:3]:labels.append('start_resources')
    return labels


def select():
    roots,k=study_data()
    ledger=[]
    for root in roots:
        if not root['deployable']:continue
        cs=root['candidates']
        a=cs[choose([c['old'] for c in cs],[c['board'] for c in cs])]
        other=[]
        for b in cs:
            if b is a or a['board'].get('terminal') or b['board'].get('terminal'):continue
            d0=b['old']-a['old']
            other.append((b,d0,observed(a,b)))
        if not other:continue
        likely=[x for x in other if x[2] and x[1]>=-5.]
        counter=salt(root['job']['seed'],root['job']['prefix'],'F holdback')%5==0
        if likely:
            b,d0,flags=max(likely,key=lambda x:(x[1],len(x[2])))
            mode='trigger'
        elif counter:
            b,d0,flags=max(other,key=lambda x:x[1])
            mode='control'
        else:
            b,d0,flags=max(other,key=lambda x:x[1])
            mode='unprobed'
        delta=b['target']-a['target']
        ledger.append(dict(job=root['job'],deck=root['deck'],plans=[a,b],d0=d0,real=delta,flags=flags,
                           mode=mode,potential=max(0.,delta),k=k))
    return ledger


def cheap(items):
    rt=Runtime()
    def run(group):
        calls=iter(group)
        matched=[]
        def score(q):
            case=next(calls)
            all_native=q['c_menu']
            original=rt.base.values([x['end'] for x in all_native],q['deck'])
            idx=choose(original,[m['end'] for m in all_native])
            indices=[]
            for endpoint in case['plans']:
                found=[i for i,m in enumerate(all_native) if m['actions']==endpoint['trace'] and m['end']==endpoint['board']]
                if len(found)==1:indices.extend(found)
            if len(indices)!=2 or q.get('approx_packets') is None:
                matched.append(dict(status='menu_or_packet_missing'))
                return idx
            selected={**q,'c_menu':[all_native[i] for i in indices],'approx_packets':[q['approx_packets'][i] for i in indices]}
            judge=ProbeJudge(rt.base,1.,True)
            begin=time.perf_counter_ns()
            judge(selected)
            verdict=judge.rows[0]
            details=verdict['details']
            result=dict(status='verified' if all(x is not None for x in details) else 'missing_approx',
                        cost=verdict['cost'],extra_score_ns=time.perf_counter_ns()-begin,
                        raw=verdict['raw'],probe=verdict['probe'],details=details)
            if result['status']=='verified':
                result['da']=verdict['probe'][1]-verdict['probe'][0]
                result['correction']=result['da']-case['d0']
            matched.append(result)
            return idx
        # One query per real decision root. G admitted these cases only when its A32 scoring RPC fired.
        js=[dict(r['job'],open=True,search=True,probe=True,transition_limit=32,one_step=True,detail=False) for r in group]
        returned=exchange(js,ASSET/rt.assets['p10']['path'],rt.outer,score)
        assert next(calls,None) is None and len(returned)==len(group)==len(matched)
        for state,row in zip(returned,matched,strict=True):row['generation_ns']=state['search_log'][0]['generation_ns']
        return matched
    return [x for pack in parallel(run,chunks(items,12),10) for x in pack]


def next_values(items,samples=4):
    rt=Runtime()
    def run(group):
        jobs=[]
        origins=[]
        for case in group:
            for i in range(samples):
                q=case['job']
                key=salt(q['seed'],q['prefix'],'F L1',i)
                for plan in case['plans']:
                    origins.append(plan)
                    jobs.append(dict(q,one_step=False,detail=False,force=plan['trace'],paired_sample=key))
        began=time.perf_counter_ns()
        states=rt.run('next',jobs)
        sampling_ns=time.perf_counter_ns()-began
        pending=[]
        observed_next=[]
        for q,previous,w in zip(jobs,origins,states,strict=True):
            route=previous['trace']
            if len(w['settled'])==1:
                f=w['settled'][0]
                c=f['cs']
                tape=[r[1] for r in f['actions']]
                after=dict(terminal=True,hp=f['hp'])
            elif w['status']=='NextConditionalC':
                c=w['unsettled_cs']
                tape=[r[1] for r in w['suffix_trace']]
                after=c[-1][1]
            else:
                observed_next.append(dict(status=w['status']));continue
            if [len(route)-1,previous['board']] not in c or tape[:len(route)]!=route or len(tape)<=len(route):
                observed_next.append(dict(status='physical_endpoint_mismatch'));continue
            hit=dict(status='pending_audit',after=after,trace=tape,from_C=previous['board'])
            observed_next.append(hit)
            pending.append((q,w,hit))
        pjobs=[]
        for q,w,rec in pending:
            pjobs.append(dict(q,force=rec['trace'][:-1]))
        began=time.perf_counter_ns()
        proofs=rt.run('next',pjobs) if pjobs else []
        audit_ns=time.perf_counter_ns()-began
        for (q,w,rec),proof in zip(pending,proofs,strict=True):
            if rec['after'].get('terminal'):
                ok=w['settled']==proof['settled']
            else:
                ok=w['unsettled_cs']==proof['unsettled_cs'] and w['suffix_trace']==proof['suffix_trace']
            rec['status']='verified' if ok else 'independent_prefix_mismatch'
        values=[]
        cursor=0
        begin_score=time.perf_counter_ns()
        for case in group:
            worlds=[observed_next[cursor+2*i:cursor+2*i+2] for i in range(samples)]
            cursor+=2*samples
            scores=[]
            for pair in worlds:
                if all(x['status']=='verified' for x in pair):
                    prediction=rt.base.values([x['after'] for x in pair],case['deck'])
                    scores.append(prediction[1]-prediction[0])
            values.append(dict(samples=worlds,priced=len(scores),delta=mean(scores) if len(scores)==samples else None))
        return values,dict(sampling_worker_ns=sampling_ns,audit_worker_ns=audit_ns,
                           score_worker_ns=time.perf_counter_ns()-begin_score,run_jobs=len(jobs),audit_jobs=len(pjobs))
    blocks=parallel(run,chunks(items,8),12)
    return [x for rows,_ in blocks for x in rows],dict(sum((Counter(cost) for _,cost in blocks),Counter()))


def experiment():
    start=time.perf_counter()
    usage=cpu()
    inventory=select()
    compared=[r for r in inventory if r['mode']!='unprobed']
    cheap_res=cheap(compared)
    for case,details in zip(compared,cheap_res,strict=True):case['trial']=details
    potential=[r for r in compared if r['trial']['status']=='verified']
    tested=[r for r in potential if r['mode']=='trigger' and r['trial']['da']>0.25]
    controls=[r for r in potential if r['mode']=='control']
    advanced=tested+controls[:24]
    l1_cost={}
    if advanced:
        values,l1_cost=next_values(advanced)
        for r,stats in zip(advanced,values,strict=True):r['L1']=stats
    table=[]
    for threshold in (.25,.75,1.5):
        for method in ('trial','L1'):
            records=[r for r in inventory if r['mode']!='control']
            flips=[]
            take=0
            for r in records:
                estimate=r.get('trial',{}).get('da') if method=='trial' else r.get('L1',{}).get('delta')
                if r['mode']=='trigger' and estimate is not None and estimate>threshold:
                    take+=1;flips.append(r['real'])
                else:flips.append(0.)
            table.append(dict(method=method,threshold=threshold,n=len(records),choices=take,
                delta=clustered([r['job']['seed'] for r in records],flips)))
    path=RAW/'f-development.json.gz';write(path,inventory)
    modegroups=defaultdict(list)
    for r in inventory:
        for x in r['flags']:modegroups[x].append(r)
    coverage={k:dict(count=len(rows),value_gap_mae=mean(abs(x['real']-x['d0']) for x in rows),
                     positive_opportunities=sum(x['real']>0 for x in rows)) for k,rows in modegroups.items()}
    summary=dict(menus=len(inventory),triggered=sum(r['mode']=='trigger' for r in inventory),
        control=len(controls),cheap_verified=len(potential),L1_attempts=len(advanced),
        L1_complete=sum(r['L1']['delta'] is not None for r in advanced),
        missed_mean=mean(r['potential'] for r in inventory if r['mode']!='trigger'),
        fit_table=table,coverage=coverage,cpu=cpu()-usage,wall=time.perf_counter()-start,L1_cost=l1_cost,
        raw=bindings(path),evidence_role='12G candidate development; P10 costs include original full-menu probe collection')
    write(OUT/'f-development.json',summary)
    print(summary,flush=True)


def review():
    previous=read(REPO/'experiments/m1-rep-12g/menu-dev-selected.json')['raw']
    assert sha(ASSET/previous['path'])==previous['sha256']
    predictions=read(ASSET/previous['path'])
    old,_=study_data()
    assert [[r['job']['seed'],len(r['job']['prefix'])] for r in old]==predictions['ids']
    keys={tuple(v):i for i,v in enumerate(predictions['ids'])}
    assert len(keys)==len(old)
    inventory=read(ASSET/read(OUT/'f-development.json')['raw']['path'])
    rows=[]
    for r in inventory:
        key=(r['job']['seed'],len(r['job']['prefix']))
        index=keys[key]
        candidates=sorted(old[index]['candidates'],key=lambda c:c['index'])
        ia,ib=[next(i for i,c in enumerate(candidates) if c['trace']==plan['trace'] and c['board']==plan['board'])
               for plan in r['plans']]
        scores={tag:float(values[index][ib]-values[index][ia]) for tag,values in predictions['predictions'].items()}
        assert abs(scores['A']-r['d0'])<1e-4
        rows.append(dict(root=key,plans=[p['trace'] for p in r['plans']],mode=r['mode'],scores=scores,
                         target=r['real'],trigger=r['flags'],candidate_cost=r.get('trial',{})))
    strata={}
    for label,panel in [('all',rows),*((k,[r for r in rows if r['mode']==k]) for k in ('trigger','control','unprobed'))]:
        costs=Counter()
        for r in panel:
            trial=r['candidate_cost']
            if trial:
                costs.update(trial['cost'])
                costs.update(generation_full_menu_ns=trial['generation_ns'],trial_pair_scoring_ns=trial['extra_score_ns'],
                             missing_trials=trial['status']!='verified')
        strata[label]=dict(n=len(panel),positive=sum(r['target']>0 for r in panel),
            finite_pair_opportunity=mean(max(0.,r['target']) for r in panel),costs=dict(costs),
            scores={tag:dict(gap_mae=mean(abs(r['scores'][tag]-r['target']) for r in panel),
                gain=clustered([r['root'][0] for r in panel],[r['target'] if r['scores'][tag]>0 else 0. for r in panel]),
                changes=sum(r['scores'][tag]>0 for r in panel)) for tag in ('A','FB','FC','BN','CN','B1','C1')})
    raw=RAW/'f-aligned-diagnosis.json.gz';write(raw,rows)
    write(OUT/'f-aligned-diagnosis.json',dict(strata=strata,source=previous,raw=bindings(raw)))
    print({k:(v['n'],v['positive'],v['scores']['C1']['gain']['mean']) for k,v in strata.items()},flush=True)


def benchmark():
    pin=read(OUT/'f-development.json')['raw']
    items=[r for r in read(ASSET/pin['path']) if 'L1' in r]
    start=time.perf_counter();spent=cpu()
    values,stages=next_values(items)
    assert all(r['L1']==x for r,x in zip(items,values,strict=True))
    cost=dict(stages,wall=time.perf_counter()-start,cpu=cpu()-spent,roots=len(items),beam_cost_not_included=True)
    write(OUT/'f-l1-cost.json',dict(source=pin,cost=cost,equivalent_to_archived=True))
    print(cost,flush=True)


if __name__=='__main__':
    {'review':review,'cost':benchmark,'experiment':experiment}[sys.argv[1] if len(sys.argv)>1 else 'experiment']()
