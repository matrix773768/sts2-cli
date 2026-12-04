"""Outcome-blind randomized-action selection and native paired continuations."""

import time
from collections import Counter
from statistics import mean

import numpy as np

from contract import ASSET, OUT, RAW, bindings, freeze_file, read, verify_seed, write
from h_runtime import Runtime, actions, chunks, parallel, roots, salt
from night_host import cpu


def decision_roots(entries):
    for q,f in entries:
        trace=[a[1] for a in f['actions']]
        if not trace:continue
        later=salt(q['seed'],q['prefix'],'offset')
        selected=sorted({i for i in (0,1,2,4,6+later%8) if i<len(trace)})
        for offset in selected:
            yield dict(q,prefix=q['prefix']+trace[:offset],one_step=True,detail=True)


def category(root,alt):
    if alt['card'] is None:
        return alt['kind']+'_'+alt['event']
    card=root['hand'][alt['card']]
    if alt['event']=='unknown_draw':
        return ('direct_draw' if card['damage'] or card['block'] else
                'paid_draw' if card['cost']>1 else 'low_cost_draw')
    return 'card_unknown_rng'


def candidate(root,alt):
    return dict(alt,category=category(root,alt))


def record(q,w):
    menu,=w['search_log']
    scored=menu.get('night_score')
    if not scored or not scored['query'].get('random'):
        return dict(seed=q['seed'],prefix_length=len(q['prefix']),status='no_random' if menu['has_reference'] else 'no_reference',
                    scan=menu.get('reveal_scan'))
    query=scored['query']
    state=query['root']
    options=[candidate(state,x) for x in query['random']]
    n=len(options)
    sid=salt(q['seed'],q['prefix'],'selection')
    ix=list(range(n))
    rng=np.random.default_rng(sid)
    rng.shuffle(ix)
    # The reference is the best actual deterministic menu entry. Sample alternatives
    # before reading any continuation value, with all native action classes admitted.
    limit=2 if n>=2 and sid%3==0 else 1
    picked=[options[i] for i in ix[:limit]]
    best=scored['choice']
    path=query['c_menu'][best]
    assert menu['has_reference'] and query['score_only'] is False
    return dict(status='eligible',job=q,root=state,deck=query['deck'],reference=path,
                reference_value=scored['values'][best],random=options,chosen=picked,scan=menu.get('reveal_scan'),
                menu_n=len(query['c_menu']),current_action=w['rows'][0]['native'])


def scan(split,world_count):
    work=list(decision_roots(roots(split,world_count)))
    by={}
    for q in work:
        group=q['seed']-(q['seed']%8)
        by.setdefault(group,[]).append(q)
    src=RAW/'r-roots'/split
    rt=Runtime()
    def block(item):
        first,qs=item
        path=src/f'w-{first}.json.gz'
        if path.exists():return bindings(path)
        raw=[w for part in chunks(qs,32) for w in rt.run('survey',part,collect=True)]
        data=[record(q,w) for q,w in zip(qs,raw,strict=True)]
        write(path,data)
        if first%256==0:print('R',split,'scan',first,flush=True)
        return bindings(path)
    pins=parallel(block,list(by.items()))
    counts=Counter()
    mechanisms=Counter()
    scans=Counter()
    for pin in pins:
        for row in read(ASSET/pin['path']):
            counts[row['status']]+=1
            for item in row.get('chosen',[]):mechanisms[item['category']]+=1
            native=row.get('scan')
            if native:scans.update({k:v for k,v in native.items() if k!='status'})
    return freeze_file(f'r-roots-{split}-{world_count}.json',dict(seeds=world_count,split=split,
                       counts=dict(counts),cases=dict(mechanisms),probes=dict(scans),scanned=len(work),files=pins))


def checked_route(rt,q,w,trace,reference,paired):
    if len(w.get('settled',[]))!=1:return dict(status=w['status'])
    f=w['settled'][0]
    tape=actions(w)
    if tape[:len(trace)]!=trace:return dict(status='forced_prefix_mismatch',tape=tape)
    if reference is not None:
        end=reference['end']
        if end.get('terminal'):
            if len(tape)!=len(trace) or end['hp']!=f['hp']:
                return dict(status='terminal_mismatch',tape=tape)
        elif [len(trace)-1,end] not in f['cs']:
            return dict(status='C_mismatch',tape=tape)
    return dict(status='audit_pending',tape=tape,hp=f['hp'],win=f['win'],potions=f['potions'],
                entry=f['entry'],cs=f['cs'],after=f['after'],action_text=[a[2] for a in f['actions']])


def label(split,source,count,primary,repeat,teacher):
    assert teacher in ('A32','U5313')
    directory=RAW/'r-labels'/split/f'{teacher}-{primary}-{repeat}'
    rt=Runtime()
    arm='pairA' if teacher=='A32' else 'pairU'
    starts=[rec for pin in source['files'] for rec in read(ASSET/pin['path']) if rec['status']=='eligible']
    start=time.perf_counter();before=cpu()
    def block(item):
        i,rs=item
        path=directory/f'{i:05}.json.gz'
        identity=salt(tuple((r['job']['seed'],r['job']['prefix'],r['reference']['actions'],
                             tuple(a['action'] for a in r['chosen'])) for r in rs))
        if path.exists():
            old=read(path)
            assert old['plan_identity']==identity and old['teacher']==teacher
            return bindings(path),old['counts'],old['valid']
        trials=[]
        rows=[dict(r,outcomes={}) for r in rs]
        for j,r in enumerate(rows):
            base=dict(r['job'],detail=False,one_step=False)
            candidates=[('reference',r['reference']['actions'],r['reference'])]+[
                (str(a['action']),[a['action']],None) for a in r['chosen']]
            for rep in range(primary+repeat):
                key=salt(base['seed'],base['prefix'],'condition',rep)
                for name,tape,reference in candidates:
                    q=dict(base,force=tape,paired_sample=key)
                    trials.append((j,name,rep,q,reference))

        def execute(which,jobs,paired):
            try:
                if paired:return rt.audit([v[0] for v in jobs],[v[1] for v in jobs],paired=True)
                return rt.run(which,jobs)
            except (RuntimeError,AssertionError,ValueError):
                if len(jobs)==1:return [dict(status='native_worker_error')]
                half=len(jobs)//2
                return execute(which,jobs[:half],paired)+execute(which,jobs[half:],paired)

        raw=[w for qs in chunks([z[3] for z in trials],48) for w in execute(arm,qs,False)]
        pending=[]
        outcomes=[]
        for (j,name,rep,q,ref),w in zip(trials,raw,strict=True):
            out=checked_route(rt,q,w,q['force'],ref,True)
            if out['status']=='audit_pending':
                if name!='reference':
                    expected=next(a['binding'] for a in rows[j]['chosen'] if str(a['action'])==name)
                    if out['action_text'][0]!=expected:out['status']='initial_binding_mismatch'
                if out['status']=='audit_pending':pending.append((q,w))
            outcomes.append(out)
        audit=iter([w for qs in chunks(pending,60) for w in execute(arm,qs,True)])
        ct=Counter()
        import hashlib
        from h_runtime import p
        for (j,name,rep,q,ref),item in zip(trials,outcomes,strict=True):
            if item['status']=='audit_pending':
                hit=next(audit)
                matches=(hit.get('status')=='verified' and all(hit[k]==item[k] for k in ('hp','win','potions','after','entry','cs'))
                         and hit['actions']==item['action_text'])
                item['status']='verified' if matches else 'replay_mismatch'
                if matches:
                    item['C_digest']=hashlib.sha256(p.orjson.dumps(item.pop('cs'),option=p.orjson.OPT_SORT_KEYS)).hexdigest()
                else:item['witness']=hit
            item['sampler']=q['paired_sample']
            ct[item['status']]+=1
            rows[j]['outcomes'].setdefault(name,{})[str(rep)]=item
        assert next(audit,None) is None
        good=0
        for r in rows:
            labels=r['outcomes']
            r['valid']=all(x[str(k)]['status']=='verified' for x in labels.values() for k in range(primary))
            if r['valid']:
                good+=1
                r['targets']={k:mean(v[str(i)]['hp']-labels['reference'][str(i)]['hp'] for i in range(primary))
                              for k,v in labels.items() if k!='reference'}
        data=dict(source=source['scanned'],plan_identity=identity,teacher=teacher,counts=dict(ct),valid=good,roots=rows)
        write(path,data)
        if i%12==0:print('R',split,'labeled block',i,dict(ct),flush=True)
        return bindings(path),dict(ct),good

    stats=Counter()
    got=0
    pins=[]
    work=list(enumerate(chunks(starts,12)))
    for wave in chunks(work,12):
        if got>=count:break
        for pin,rows,n in parallel(block,wave,12):
            pins.append(pin)
            stats.update(rows)
            got+=n
    index=RAW/'indices'/f'r-{split}-{teacher}-{primary}-{repeat}-{count}.json'
    write(index,dict(files=pins,valid=got,limit=count,teacher=teacher,primary=primary,repeat=repeat,
                     split=split,counts=dict(stats),source=source))
    summary=dict(split=split,engine=teacher,primary=primary,repeat=repeat,root_limit=count,ready=min(got,count),
                 actual_valid=got,index=bindings(index),wall=time.perf_counter()-start,cpu=cpu()-before,counts=dict(stats))
    write(OUT/f'r-label-{split}-{count}.json',summary)
    return summary


def corpus_receipt(summary,compact=False):
    index=read(ASSET/summary['index']['path'])
    roots=[]
    for row in index['files']:
        for r in read(ASSET/row['path'])['roots']:
            verify_seed(index['split'],r['job']['seed'])
            if r['valid']:
                if compact:r.pop('outcomes')
                roots.append(r)
                if len(roots)==index['limit']:return roots
    return roots


def k_pilot(receipt):
    roots=corpus_receipt(receipt)
    scores={1:[],4:[],8:[]}
    for row in roots:
        source=row['outcomes']
        ref=source['reference']
        for k,v in source.items():
            if k=='reference':continue
            if any(v[str(i)]['status']!='verified' or ref[str(i)]['status']!='verified' for i in range(16)):continue
            dif=np.array([v[str(i)]['hp']-ref[str(i)]['hp'] for i in range(16)])
            for n in scores:scores[n].append((dif[:n].mean(),dif[8:].mean()))
    summary={}
    for n,pairs in scores.items():
        a,b=np.asarray(pairs).T
        meaningful=(a!=0)&(b!=0)
        summary[n]=dict(n=len(a),rmse=float(np.mean((a-b)**2)**.5),mean=float(a.mean()),
                       sign=float(np.mean(a[meaningful]*b[meaningful]>0)) if meaningful.any() else None)
    n=8 if summary[8]['rmse']<.85*summary[4]['rmse'] else 4
    return freeze_file('r-pilot-noise.json',dict(teacher=receipt['engine'],roots=len(roots),results=summary,
        primary=n,rule='8 only if gap rms versus disjoint 8 improves by at least 15%',pilot=receipt))
