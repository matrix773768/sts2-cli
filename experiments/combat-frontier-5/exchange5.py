"""Decision callbacks, separate from experiment management and reference data."""
from collections import Counter
from statistics import fmean
from time import perf_counter

def strict(menu,values,threshold):
    if values[0] is None:return menu[0]
    winner=0
    for i,x in enumerate(values):
        if x is not None and x>values[winner]:winner=i
    return menu[winner] if values[winner]-values[0]>threshold else menu[0]

def first(estimates,ordered):
    chosen='F'
    if 'F' in estimates:
        best=max(estimates,key=estimates.get)
        if estimates[best]-estimates['F']>1:chosen=best
    return next(i['path'][0]for i in ordered if i['id']==chosen)

def exchange(lab,job,arm,*,trace=False,budget=96):
    """One exchange per physical battle. C inference is shared, including H/F guards.
    Neither C forward nor the raw conditional model controls queue ownership.
    """
    import native22 as nv
    assert arm=='B2-NBC'and job['task']=='A' and not trace and not job.get('prefix')
    offset=len(job['outer_query']['prefix'])
    req=dict(job,open=True,search=True,transition_limit=budget,audit_root=False,profile1=True,
        chance_cached=True,chance_full=True,chance_track=False,chance_trace=False,
        chance_online=False,chance_hard=True,chance_ordinary=True,first_ordinary=True)
    b,c=[],[]
    pending=None
    keyset=None
    meters=Counter()
    for lane in lab.lanes.values():lane.clock=Counter()
    def callback(q):
        nonlocal pending,keyset
        if 'chance_key_request'in q:
            assert keyset is None
            j=q['chance_key_request']
            keys=nv.first_world_key(job['seed'],offset+j)
            keyset=j,keys
            return keys
        if 'first_offer'in q:
            o=q['first_offer']
            assert pending is None and o['room']in nv.ORDINARY
            root=dict(id=f"{job['seed']}:{offset+o['step']}",job=job)
            actions=nv.ordered_candidates(o)[:4]
            keys=nv.make_keys(root,'online-C',2)
            pending=o,root,actions,keys
            return dict(actions=[a['path'][0]for a in actions],keys=keys)
        if 'first_quotes'not in q:return lab.lanes['JB'].outer(q)
        o,root,actions,keys=pending
        pending=None
        pairs=nv.read_quotes(q,actions,root,keys,lab.lanes['JB'],o['deck'])
        raw=(row for pack in q['first_quotes']for row in pack['rows'])
        for (record,_),physical in zip(pairs,raw,strict=True):
            if 'rejected_public_fields'in physical:record['rejected_public_fields']=physical['rejected_public_fields']
        estimates=nv.certified_quotes([(dict(v,verified=proof is not None),proof)for v,proof in pairs],actions)
        chosen=first(estimates,actions)
        stop=next(x for x in o['prefixes']if x.get('reference')and 'event'in x)
        c.append(dict(step=o['step'],entry=o['entry_step'],room=o['room'],actor=o['actor'],chosen=chosen,
            applied=chosen!=o['actor'],estimates=estimates,candidates=actions,mechanism=stop['event']+'/'+stop['binding']['kind'],
            public=nv.digest((o['board'],o['masked'],o['deck'])),samples=[r for r,_ in pairs]))
        return chosen
    def score(q):
        nonlocal keyset
        model=lab.score_lane(q,arm,q['room']in nv.HARD)
        i,values=model.score(q)
        root=q.get('chance_root')
        if root is None:return i,values
        step,keys=keyset
        keyset=None
        assert step==root['entry_step']+len(root['tape'])
        assert keys==[s['key']for s in q['chance_samples']]
        rows=[]
        for s in q['chance_samples']:
            x=nv.normalize(s,model,q['deck'],root['actor'])
            if 'rejected_public_fields'in s:x['rejected_public_fields']=s['rejected_public_fields']
            rows.append(x)
        quote=None if any('failure'in r for r in rows)else fmean(r['quote']for r in rows)
        take=quote is not None and values[i]-quote>1
        b.append(dict(step=step,entry=root['entry_step'],room=q['room'],actor=root['actor'],quote=quote,
            applied=take,chosen=i,samples=rows,path=q['c_menu'][i]['actions'],board=nv.digest((root['board'],root['masked'],q['deck']))))
        return i+len(values)*take,values
    t=perf_counter()
    world,answers,_=yield req,score,callback,meters
    duration=perf_counter()-t
    assert pending is None and keyset is None
    priced=[l for l in world['search_log']if 'chosen'in l or 'score_only'in l]
    for l,(menu,_,values)in zip(priced,answers,strict=True):
        assert l['options']==menu
        l['scores']=values
    data=nv.summarize(world,arm,duration,dict(meters,C_score={k:dict(l.clock)for k,l in lab.lanes.items()}),b,c)
    return world,dict(data,b_conditional_samples=sum(len(x['samples'])for x in b),c_inline_proof_s=0)
