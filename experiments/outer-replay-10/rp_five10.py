"""One RP7 development tree for the otherwise absent five-step interface.
Separate only: not eligible as a new world. No production until the frozen panel finishes.
"""
from rp_roots10 import *
from rp_native10 import phasefile,guard,produce,init_check
CASE=2122583499
FIVE_CONFIG=dict(phases={'FA':4,'FB':4},extended=1,H_count=0)
def prepare():
    seeds=fast(SEVEN/'results/partition.json.gz')['partition']['order']['dev']
    assert CASE==seeds[2] and CASE not in read(PLAN)['order']['held']+PILOTS
    ref=pin(SEVENTH/f'origins/dev/{CASE}.json.gz')
    d=fast(open_pin(ref))
    assert d['verified'] and d['seed']==CASE and d['identity']==FIX
    w=d['world']
    windows=menu_windows(w,1)
    j=min(range(len(windows)-4),key=lambda x:sig(['history-five',CASE,x]))
    group=windows[j:j+5]
    assert len({x[1]['floor'] for x in group})==5
    db={}
    for h in range(1,6):
        u=source(CASE,'five',ref,w,group[0][0],[x[1] for x in group[:h]])
        u.pop('public')
        u=prefix(u,h)
        assert not qualify(u)
        if h<=3:u['native']=[check_prefix(u,m) for m in seq(h)]
        db[u['id']]=u
    item=dict(seed=CASE,act=1,status='accepted',length=5,role='five',region=u['region'],ref=ref)
    return dict(role='five',subjects=[item],db=db)

def lock_five():
    from rp_locks10 import cpu,membership,keylist,isolated,design
    gate(850000000)
    gc.disable()
    if not paper('five').exists():
        panel=prepare()
        put5(LIB/f'{CASE}.json.gz',dict(summary=panel['subjects'][0],problems=list(panel['db'].values())))
        put5(paper('five'),panel)
    root=fast(paper('five'))
    old=fast(PR/'lock.json.gz')
    alloc=membership(root,'five',FIVE_CONFIG)
    p,c=cpu(root['db'],alloc,old)
    plan=design(root['db'],p,FIVE_CONFIG)
    jobs={g:[t for t in ts if t['depth']==5] for g,ts in plan.items()}
    keys=keylist(root['db'],jobs)
    for name in ('key','actor'):
        for role in ('held','pilot'):
            assert not {r[name] for r in keys}&{r[name] for r in fast(lockfile(role))['keys']}
    for t in jobs['FA']:
        for m in t['moves']:check_prefix(root['db'][t['id']],m)
    print('RP7 DEV five',c,'scheduled',sum(len(t['moves'])*t['n'] for ts in jobs.values() for t in ts),flush=True)
    print(put5(lockfile('five'),dict(inputs=pin(paper('five')),prior=pin(JOB/'previous.json'),settings=FIVE_CONFIG,
        prediction=p,tasks=jobs,keys=keys,isolation=isolated(keys),time=now().isoformat(),clocks=c)),flush=True)

def measure(n):
    assert all(phasefile(g).exists() for g in ('A','B','HA','HB'))
    frozen=guard('five')
    with ProcessPoolExecutor(n) as pool,ProcessPoolExecutor(2,initializer=init_check) as audit:
        for g,ts in frozen['tasks'].items():
            if not produce(g,ts,pin(lockfile('five')),pool,audit,n):return
if __name__=='__main__':
    if sys.argv[1]=='lock':lock_five()
    elif sys.argv[1]=='measure':measure(int(sys.argv[2]))
    else:raise ValueError(sys.argv)
