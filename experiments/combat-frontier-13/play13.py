"""Pre-lock, common menu pricing, fresh live runs, then conditional settlement."""
import arena13 as ar
from arena13 import *
from concurrent.futures import ProcessPoolExecutor,as_completed
FIX=OLD/'fixed.gz';HARD=OLD/'panel-hard.gz'
MATCH=['H0','H1','H4','H16','M16']
def check_source():
    assert digest(FIX)=='629c80784c0a0d474d61476e6e915ec30da27c9a235e223ce7a13767f9aeba39'
    assert digest(HARD)=='a0e88ea08ca90ff82cb7a2f430bf550801e877d93ef86b4a2ce4bdb3013f3738'
    return read(FIX),read(HARD)
def path(kind,i):
    return W/kind/f'{i:03d}.gz'
def lock(workers='6'):
    guard(300000000);mount()
    fix,battle=check_source()
    empty=set();roots=[];people=[];fights=[]
    source=read(OLD/'index.json')
    for i,r,t in fix:
        assert source[r['id']]==r and r['split']=='fixed' and t['case']==r['id']
        assert len(roots)==i and len(t['prefix'])==t['step']
        f=PRE/(t['root']+'.gz')
        x=read(f);assert x['t']==t and x['r']==r and x['i']==i
        assert sig(x['q']['board'])==t['base']
        roots.append([t['root'],r['donor'],r['cell'],digest(f)])
    for r,b in battle:
        assert r==source[r['id']] and r['split']=='battle' and r['cell']in CELLS
        assert b['room']==r['cell'][1:] and b['act']==int(r['cell'][0])
        fights.append([r['id'],r['donor'],r['cell'],sig(b)])
    proofs=[read(W/f'exercise{i}.gz')for i in range(2)]
    for n in ARMS+['Adapter']:
        vs=proofs[0]['items']
        assert all(v[n]['base']==proofs[1]['items'][j][n]['base'] for j,v in vs.items())
        assert any(v[n]['base']['tape']!=v[n]['alt']['tape']for v in vs.values())
    for rows in (roots,fights):
        assert len(set(t[0] for t in rows))==len(rows)
        print(len(rows),len(set(t[1]for t in rows)),Counter(t[2]for t in rows))
        people.append({t[1] for t in rows})
    assert [len(roots),len(fights)]==[96,154]and not people[0]&people[1]
    freeze('rosters',roots=roots,fights=fights,anchor=[digest(FIX),digest(HARD)],workers=int(workers),
        model=digest(W/'models.json'),live=ARMS,common=MATCH,private=13007,seed=1313,
        trials=16,salt=13771000000000000,arms='Round robin rotated within case. Original Plan roll6 limit384. All official arms equal original search budget. Time includes per-edge bookkeeping and physical execution.',
        measure='All roots equal. Per-root mean over paired external keys, unmatched commitments never assigned a value. Historical fights equal cells plus micro mean, all attempts. Paired donor bootstrap x4000, 13078. Clock diagnostic single worker if cost substantial.',
        pilot=[digest(W/f'exercise{i}.gz')for i in range(2)],code=code('arena13.py','play13.py'))
def archived(i,r,t):
    f=PRE/(t['root']+'.gz')
    assert digest(f)==stage('rosters')['roots'][i][3]
    x=read(f);assert x['r']==r and x['t']==t
    return x
def common():
    s=stage('rosters');check(s['code']);src,a=boot()
    import fixed11
    load_net(MATCH)
    res=[];t0=now()
    for i,r,t in check_source()[0]:
        x=archived(i,r,t)
        arms={'Plan':fixed11.same(x,None)}
        for n,q in a.engines.items():
            q.reset()
            arms[n]=dict(fixed11.same(x,q),times=q.counts,prices=q.log)
        save(path('common',i),dict(arms=arms,trial=sig(x['old']),root=t['root']))
        res.append({m:v['pick'] for m,v in arms.items()})
        if i%16==15:print(i,now()-t0,flush=True)
    print(Counter(n for d in res for n in d if d[n]!=d['Plan']))
    freeze('common_lock',refs=digest(W/'rosters.json'),fingerprints=[digest(path('common',i))for i in range(96)],choices=res)
def orient(i):
    # All six permutations, including reversal.
    seq=ARMS[i%3:]+ARMS[:i%3]
    return seq[::-1] if i%6>=3 else seq
def compact(z):
    x=z['result'];w=x['world']
    for l in w['search_log']:
        l['options']=[dict(actions=a['actions'])for a in l['options']]
        l['prefixes']=[dict(prefix=a['prefix'],event=a['event'],reveal_action=a['reveal_action'])for a in l['prefixes'] if a.get('event')]
    x['world']={k:w[k]for k in ('world','search_log','settled','steps','status','ov_fights','ov_end','tape','audit_root_public')}
    z['result']={k:x[k]for k in ('world','trace11','f11','models11','wall')}
    return z
def reference_data(i,r,t):
    reference=archived(i,r,t)
    assert stage('common_lock')['fingerprints'][i]==digest(path('common',i))
    pre=read(path('common',i))['arms']
    return [(job,sig([msg['columns'],msg.get('deck')]))for job,msg in reference['old']],pre
def actual(host,r,b,t,i,prepared):
    a=ar.a;refshots,pre=prepared
    found=[];shots=[]
    class Capture(a.Leaf):
        def update(self,msg):
            job=self.job
            answer=super().update(msg)
            if self.q['step']==t['step']:
                found.append(self.q);shots.append((job,msg))
            return answer
    arms={}
    a.public7.dispatch=Capture
    try:
        for n in orient(i):
            found.clear();shots.clear()
            z=one(host,b,'Adapter' if n=='Plan' else n,dict(audit_force=t['prefix']))
            x=z['result'];w=x['world'];l=w['search_log'][0];f=l['f6'];d=f['result7']
            assert l['step']==t['step'] and f['offer']['words']==t['words']
            assert sig(found[0]['board'])==t['base'] and len(shots)==len(d['steps'])
            assert w['tape'][:t['step']+len(f['commit'])]==t['prefix']+f['commit']
            assert f['commit']==t['words'][f['pick']]
            for j,(job,msg)in enumerate(shots):
                if j>=len(refshots):continue
                ref,old=refshots[j]
                if not j:assert ref==job
                if job==ref:assert sig([msg['columns'],msg.get('deck')])==old
            assert all(v==u or abs(v-u)<=.0003 for v,u in zip(pre[n]['c'],d['steps'][0]['values'],strict=True))
            if n=='Plan':assert f['pick']==pre[n]['pick']
            arms[n]=dict(pick=f['pick'],commit=f['commit'],decision=d,offer=f['offer'],trace=x['trace11'][0],
                trials=[sig([j,msg['columns'],msg.get('deck')]) for j,msg in shots],prices=z['prices'],
                seconds=z['dt'],times=z['times'],tape=w['tape'],hp=w['settled'][0]['hp'])
    finally:a.public7.dispatch=a.dispatch
    assert len({v['trials'][0] for v in arms.values()})==1
    return dict(i=i,root=t['root'],arms=arms)
def lock_choices():
    rows=[];counts=Counter();seen=set()
    lock=stage('rosters')
    for i,r,t in check_source()[0]:
        p=path('actual',i);d=read(p)
        assert d['root']==t['root']
        actions=[];mapping={}
        for n in ARMS:
            v=d['arms'][n];a=v['commit'];assert a==t['words'][v['pick']]
            if a not in actions:actions.append(a)
            mapping[n]=actions.index(a)
        keys=[lock['salt']+i*1000+j for j in range(lock['trials'])]
        assert not seen.intersection(keys);seen.update(keys)
        rows.append(dict(id=r['id'],root=t['root'],prefix=t['prefix'],arms=mapping,words=actions,keys=keys,sha=digest(p)))
        counts.update(cards=len(actions),tickets=len(actions)*len(keys))
    freeze('choices',rosters=digest(W/'rosters.json'),common=digest(W/'common_lock.json'),rows=rows,counts=counts)
    print(counts,Counter(tuple(r['arms'].values())for r in rows))
def ticket(host,b,j,keys):
    rows=[]
    for k in keys:
        for side in list(range(len(j['words'])))[::1-2*(k%2)]:
            pre=j['prefix']+j['words'][side];start=now()
            z=host.run(b,ar.src.j.cfg('Plan'),dict(audit_force=pre,resalt_at=len(j['prefix']),resalt_key=k))
            w=z['world'];s,=w['settled']
            assert w['tape'][:len(pre)]==pre and (not w['search_log']or w['search_log'][0]['step']==len(pre))
            assert (s['hp']>0)==s['win'] and not host.fence.denied
            rows.append(dict(key=k,side=side,hp=s['hp'],win=s['win'],tape=w['tape'],seconds=now()-start))
    return dict(root=j['root'],rows=rows)

def shard(kind,subset):
    t=now();src,a=boot()
    d=stage('rosters');fix,hard=check_source()
    if kind!='ticket':load_net(ARMS)
    choices=stage('choices')['rows'] if kind=='ticket' else None
    jobs=[];prepared={}
    for i in subset:
        path_out=path(kind,i)
        if path_out.exists():continue
        if kind=='whole':
            r,b=hard[i];assert sig(b)==d['fights'][i][3]
        else:
            _,r,_=fix[i];b=src.entry(r)
        if kind=='actual':prepared[i]=reference_data(i,r,fix[i][2])
        if kind=='ticket':assert choices[i]['sha']==digest(path('actual',i))
        jobs.append((i,r,b,path_out))
    if not jobs:return 0
    with closing(connect())as host:
        ready=now();cpu0=cpu()
        for p,(i,r,b,dest) in enumerate(jobs):
            guard(10000000)
            if kind=='actual':out=actual(host,r,b,fix[i][2],i,prepared[i])
            elif kind=='ticket':
                j=choices[i];assert j['id']==r['id']
                out=ticket(host,b,j,j['keys'])
            else:
                assert kind=='whole'
                out={n:compact(dict(one(host,b,n),case=r)) for n in orient(i)}
            save(dest,out)
            if not p or p%4==3:print(kind,os.getpid(),p+1,len(jobs),i,round(now()-ready,2),flush=True)
        ident=identity(host)
    save(W/'workers'/f'{kind}_{os.getpid()}_{time.time_ns()}.gz',dict(ident=ident,setup=ready-t,seconds=now()-ready,
        own=cpu()-cpu0,ids=[j[0]for j in jobs],private=private_bytes()))
    return len(jobs)
def run(kind):
    start=now();d=stage('rosters')
    verify_runner(d);guard(50000000)
    assert d['model']==digest(W/'models.json') and d['live']==ARMS
    assert stage('common_lock')['refs']==digest(W/'rosters.json')
    if kind!='actual':assert stage('choices')['common']==digest(W/'common_lock.json')
    assert kind in ('whole','actual','ticket')
    n=154 if kind=='whole' else 96
    todo=[i for i in range(n) if not path(kind,i).is_file()]
    workers=d['workers']
    with ProcessPoolExecutor(workers)as pool:
        jobs=[pool.submit(shard,kind,todo[j::workers])for j in range(workers)]
        for item in as_completed(jobs):print('completed',item.result(),flush=True)
    print(kind,now()-start)
    freeze('done_'+kind,files=[digest(path(kind,i))for i in range(n)],seconds=now()-start,attempt=todo)
    if kind=='actual':lock_choices()

def verify_runner(d):
    if digest(E/'play13.py')==d['code']['play13.py']:return check(d['code'])
    # Plan depth-0 jobs have resolved HP and never issue a deck. Repair only
    # the diagnostic digest. Reconstruct and validate the exact locked program.
    check({'arena13.py':d['code']['arena13.py']})
    orig=(E/'play13.py').read_bytes().split(b'\ndef verify_runner(d):')[0]
    orig=orig.replace(b"msg.get('deck')",b"msg['deck']").replace(b"verify_runner(d)",b"check(d['code'])")
    assert sha(orig)==d['code']['play13.py']
    p=W/'depth0.json'
    if not p.exists():
        assert not list((W/'actual').glob('*.gz'))
        put(W/'before_clock/play13.py',orig)
        freeze('depth0',fix='Permit absent deck only in witness hash of HP-only results',
            prior=d['code'],code=code('arena13.py','play13.py'),clock=digest(W/'clock_fix.json'))
    check(stage('depth0')['code'])
