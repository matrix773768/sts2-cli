"""All model choices made on CPU before any measurement in their split."""
from rp_roots10 import *
from risk9 import public8,means,Batch8,load_bundle,fingerprint9,assemble,score_one
from rp_plan9 import MODELS9
from rp_tests9 import configure
from rp_domains9 import check_extra
from itertools import chain

def tag10(u,phase):
    return 'tree10/'+phase+'/'+u['id']
def named(u,h):
    return f"{u['seed']}-{u['act']}-d{h}"
def roster(u):
    return enemies(u,'tree10-regional')
def membership(panel,role,settings):
    db=panel['db']
    selected=[]
    for s in panel['subjects']:
        if s['status']!='accepted':continue
        u=db[named(s,3)]
        selected.append(u)
    hset={v['id'] for v in sorted(selected,key=lambda a:sig(['H10',a['seed']]))[:settings['H_count']]}
    extra=sorted([r for r in panel['subjects'] if r.get('length',0)>=4],key=lambda a:sig(['long10',a['seed']]))
    es={r['seed']:r['length'] for r in extra[:settings['extended']]}
    rows=[]
    for u in selected:
        for pos,e in enumerate(roster(u)):
            assert e in ALL[u['region']][pos*3:pos*3+3]
            rows.append(dict(id=u['id'],seed=u['seed'],act=u['act'],region=u['region'],enemy=e,tier=e.split('_')[-1],
                H=u['id'] in hset,horizon=es.get(u['seed'],3)))
    return rows

def layouts(db,u,h):
    states=[];detail=[]
    for depth in range(1,h+1):
        p=db[named(u,depth)]
        assert p['start']==u['start'] and p['menus']==db[named(u,h)]['menus'][:depth]
        for j,m in enumerate(seq(depth)):
            end=endpoint(p,m)
            assert end['deck']==assemble(p,m)['deck']
            size=len(u['start']['deck'])
            assert end['deck'][:size]==u['start']['deck']
            assert len(end['deck'])==size+sum(i!=3 for i in m)
            if all(i==3 for i in m):assert end==u['start']
            view=[public8(end,k) for k in ('N','H')]
            states.append(view)
            detail.append(dict(id=p['id'],path=list(m),state=sig(end),deck=sig([end['deck'],end['instances']]),
                N=sig(view[0]),H=sig(view[1]),proof=p['native'][j] if depth<=3 else None,
                added=[[k,a,size+sum(t!=3 for t in m[:k])] for k,a in enumerate(m) if a!=3]))
    return states,detail

def cpu(db,items,old):
    configure('cpu')
    corpus=fast(EIGHT/'results/corpus.json.gz')
    atlas=corpus['meta']['atlas']
    assert sig(atlas)==old['atlas']
    nets={};pins={}
    for seed,s in zip(RUNS,old['predictions'],strict=True):
        file=PR/f'weights-{seed}.npz'
        pins[str(seed)]=sha(file)
        assert s['seed']==seed and pins[str(seed)]==s['models']['sha256']
        net=load_bundle(file,MODELS9)
        nets[seed]={a:net[a] for a in ARMS}
    results=[];tree={};timing=Counter()
    for row in items:
        t=time.perf_counter()
        u=db[row['id']];h=row['horizon'];e=row['enemy']
        assert atlas[e]['region']==u['region']
        if u['id'] not in tree:
            states,detail=layouts(db,u,h)
            tree[u['id']]=detail
            timing['assembly']+=time.perf_counter()-t
        else:assert detail==tree[u['id']]
        timing['logical_nodes']+=len(detail)
        start=time.perf_counter()
        pred={(s,a):{} for s in RUNS for a in ARMS}
        # Keep each horizon in its own batch, share a score for exact public duplicates.
        for depth in range(1,h+1):
            for high,protocol in enumerate(('N','H')):
                arm='V7' if not high else 'M999-N'
                ids={d[protocol]:i for i,d in enumerate(detail) if len(d['path'])==depth and d[protocol] not in pred[RUNS[0],arm]}
                if not ids:continue
                packed=Batch8([(states[i][high],e) for i in ids.values()],atlas,'cpu',bool(high))
                timing['encoded']+=len(ids)
                for (s,a),memo in pred.items():
                    if (a!='V7')!=bool(high):continue
                    v=means(a,nets[s][a],packed,old['s0']).tolist()
                    memo.update(zip(ids,v,strict=True))
                    timing['forward']+=len(v)
        timing['inference']+=time.perf_counter()-start
        for (s,a),memo in pred.items():
            values=[memo[d['N' if a=='V7' else 'H']] for d in detail]
            scores=dict(zip(nodes(h),values,strict=True))
            choices={str(n):policy({p:v for p,v in scores.items() if len(p)<=n},n) for n in range(3,h+1)}
            results.append(dict(id=u['id'],enemy=e,arm=a,run=s,values=values,picks=choices))
    return dict(fingerprints=pins,nets={str(s):{a:fingerprint9(n) for a,n in q.items()} for s,q in nets.items()},
        trees=tree,results=results,allocation=items),dict(timing)

def design(db,choices,config):
    jobs={}
    for g in config['phases']:
        tasks=[]
        for part in choices['allocation']:
            e=part['enemy'];u=db[part['id']]
            if g.startswith('H') and not part['H']:continue
            matches=[v for v in choices['results'] if v['id']==u['id'] and v['enemy']==e]
            assert len(matches)==len(RUNS)*len(ARMS)
            for depth in range(1,part['horizon']+1):
                if depth>3 and (g.startswith('H') or g.startswith('P')):continue
                moves=seq(depth) if depth<=3 else sorted({tuple(p['path']) for v in matches for p in v['picks'][str(depth)].values()})
                slices=4
                for i in range(0,len(moves),slices):
                    tasks.append(dict(g=g,id=named(u,depth),seed=u['seed'],enemy=e,depth=depth,root=u['id'],
                        n=config['phases'][g],tag=tag10(u,g),arms='H' if g.startswith('H') else 'N',
                        moves=[list(m) for m in moves[i:i+slices]]))
        jobs[g]=tasks
    return jobs
def keylist(db,jobs):
    keys={};actors={}
    for g,tasks in jobs.items():
        for t in tasks:
            u=db[t['id']]
            for k in range(t['n']):
                q,a=makeq(u,t['moves'][0],t['enemy'],'full',t['tag'],k)
                key=str(q['key'])
                meta=dict(g=g,id=t['root'],enemy=t['enemy'],k=k,key=key,actor=a)
                assert keys.setdefault(key,meta)==actors.setdefault(a,meta)==meta
    return list(keys.values())

def isolated(keys):
    from rp_groups9 import PR as RP8
    old=[]
    for p in (PR,RP8):
        old.extend(v for z in fast(p/'observations.json.gz').values() for b in z for v in b['rows'])
    old.extend(fast(PR/'keys.json.gz')['keys'])
    c=fast(RP8/'corpus.json.gz')['data']
    old.extend(r for b in c['train']+c['dev'] for r in b['N'])
    if lockfile('pilot').exists() and keys[0]['g']=='A':old.extend(fast(lockfile('pilot'))['keys'])
    for f in ('key','actor'):assert not {q[f] for q in keys}&{q[f] for q in old}
    return dict(prior=len(old),extra=check_extra(keys))
PILOT=dict(phases={'PN':4,'HP':2},H_count=1,extended=0)
def lock(role,settings):
    gate(1100000000)
    assert (JOB/'previous.json').exists() and not (JOB/'samples'/next(iter(settings['phases']))).exists()
    gc.disable()
    src=fast(paper(role))
    items=membership(src,role,settings)
    assert items
    old=fast(PR/'lock.json.gz')
    test=test10()
    pred,tim=cpu(src['db'],items,old)
    jobs=design(src['db'],pred,settings)
    keys=keylist(src['db'],jobs)
    extra=isolated(keys)
    assert read(NINTH/'closed.json')['manifest']==sha(PR/'manifest.json')
    print(role,'roots',len(pred['trees']),'enemies',len(items),'calls',
        {g:sum(t['n']*len(t['moves']) for t in tasks) for g,tasks in jobs.items()},tim,flush=True)
    print(put5(lockfile(role),dict(inputs=pin(paper(role)),prior=pin(JOB/'previous.json'),
        settings=settings,prediction=pred,tasks=jobs,keys=keys,isolation=extra,time=now().isoformat(),
        tests=test,clocks=tim,allocation=pin(PLAN) if role=='held' else None)),flush=True)

if __name__=='__main__':
    role=sys.argv[1]
    assert role in ('pilot','held')
    lock(role,PILOT if role=='pilot' else read(PLAN)['rules'])
