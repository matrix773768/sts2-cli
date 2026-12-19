"""Blind engineering checks, equivalence, menu invariance and rollout dose."""
from od_run import *
from od_models import *
from collections import Counter
import copy
def pre():
    guard()
    started=time.perf_counter()
    counts=Counter()
    trial={}
    trace=load(Y/'pilot.json')
    assert len(trace['rows'])==96
    assert len(load(Y/'parity.json')['rows'])==8
    keys=[]
    for seed,arm,h,size,wall,cpu,restore_count in trace['rows']:
        p=Y/'pilot'/f'{seed}-{arm}.gz'
        assert digest(p)==h
        a=load(p)
        w=a['world']
        assert a['verified'] and a['verification']=='FULL'
        assert len(w['od_entries'])==restore_count
        counts['restore']+=restore_count
        assert len(w['od_entries'])==sum(f['room']=='Boss' for f in w['settled'])
        for e in w['od_entries']:
            assert e['target']==[e['boss'],'Boss',e['act']]
            assert e['ascension']==10
        idx={x['step']:x for x in w['rows']}
        for q,m in zip(a['inputs'],a['model_requests'],strict=True):
            j=q['step']
            x=idx[j]
            assert q['public']==x['ov_pre'] and q['decision']==x['ov'] and q['legal']==x['menu'] and m['choice']==x['action']
            counts[arm+'/'+m['reason']]+=1
            if arm=='S':
                from os1_policy import act
                public={k:q['public'][k] for k in ('act','floor','pos','moves','monster_visits','elite_visits','deck','hp','max','gold','relics','potions','belt')}
                assert act(dict(q,public=public),rule())[0]==m['choice']
            elif 'raw' in m:
                i,v=choose(m['raw'],m['base'])
                assert i==m['choice']
                np.testing.assert_array_equal(v,m['score'])
                trial.setdefault((arm,q['public']['act']),(q,m))
                for e in w['od_entries']:
                    if e['act']==q['public']['act']:assert e['boss']==q['boss']
        keys.append((seed,arm))
    assert len(set(keys))==96 and counts['restore']>0 and len(trial)==8
    for (arm,act),(q,m) in trial.items():
        changed=dict(copy.deepcopy(q),seed=-1,unrevealed_deck=['X'],future=['bogus'],outcome=-1)
        changed['public']['hidden_rng']='never used'
        assert policy(arm,changed)[1]==m
        # Reorder physical candidates while retaining original native bindings.
        ids=[2,0,3,1]
        z=q['decision']['candidates']
        s=[r.public8(dict(q['public'],**z[j]['projection']),'N') for j in ids]
        pack=r.batch([(b,e) for e in m['enemies'] for b in s],'cpu')
        a=np.stack([r.pred(n,pack).reshape(4,4) for n in nets()[arm]])
        np.testing.assert_allclose(a,np.asarray(m['raw'])[:,:,ids],atol=.0001,rtol=0)
        assert choose(a[:,:,np.argsort(ids)],m['base'])[0]==m['choice']
    seq=trace['times']
    rate=.7*min((b[0]-a[0])/(b[1]-a[1]) for a,b in zip(seq,seq[1:]))
    before=shutil.disk_usage(Y).free
    reserve=max(q[3] for q in trace['rows'])*3120*2+10**9
    assert before-reserve>125e9
    dose=load(Y/'dose.json')
    assert dose['n']==512 and dose['reservation']==digest(Y/'reservation.json')
    code={p.name:digest(p) for p in D.iterdir() if p.suffix in ('.py','.rs','.md')}
    data=dict(n=512,seeds=dose['confirm'],sample=[0,171,342,511],source=code,reference='M-L',
              nominal=rate,observed=seq,space=before,reserve=reserve,boot=[20261219,20000],
              dose=digest(Y/'dose.json'),cold=digest(Y/'cold.json'),build=digest(Y/'build.json'),
              counts=dict(counts),engineering=time.perf_counter()-started,prelock=time.time())
    print(data['counts'],rate,reserve,data['observed'],flush=True)
    put(Y/'lock.json',data)
if __name__=='__main__':
    with lock():pre()
