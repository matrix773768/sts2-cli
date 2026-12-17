"""RP12 sharded protocol adapted to RP13B. Pilot, train and validation keys never intersect."""
from lab13b import *
from rp_native12 import *
from rp_transfer12 import decide_window,prefix,terms,check_prefix,qualify,source,enemies,libpath,rec,SOURCE
from rp_pool12 import poolmap
from rp_select12 import allocate_tiers,unique,world_round,rank
def triple_origin(arg):
    s,pos,tag=arg
    f=libpath(tag,s)
    if f.exists():return pin(f)
    gate()
    r=read(SOURCE/tag/f'{s}.json')
    assert r['split']==sha(PLAN)
    meta=dict(pos=pos,seed=s,status='technical')
    db=[]
    if 'file' in r:
        ref=r['file']
        w=rec(ref,s)['world']
        roots,pref,z=decide_window(w,s,pos)
        meta.update(roots=roots,preferred=pref,status='no_window')
        if z:
            row,menus=z
            meta.update(status='excluded',chosen=[m['step'] for m in menus[:3]])
            for i in range(1,4):
                u=source(s,tag,ref,w,row,menus[:i])
                u.pop('public')
                u=prefix(u,i)
                error=qualify(u)
                if not error:
                    try:u['native']=[check_prefix(u,q) for q in seq(i)]
                    except (ValueError,AssertionError) as e:error=str(e) or 'state'
                if error:
                    meta.update(reason=error)
                    db=[]
                    break
                if db:assert u['menus'][:-1]==db[-1]['menus']
                u.update(target=enemies(u,'eleven-regional'),id=f'{s}_{tag}_d{i}')
                db.append(u)
            if db:meta.update(status='accepted',act=u['act'],region=u['region'])
    return put5(f,dict(meta=meta,db=db))

def triple(tag):
    order=read(PLAN)['order'][tag]
    seeds=order if tag=='trial' else order[:read(RULE)['count'][tag]]
    f=roster(tag)
    if not f.exists():
        refs=list(poolmap(triple_origin,[(s,i,tag) for i,s in enumerate(seeds)],min(len(seeds),10),CUTOFF,4))
        put5(f,dict(refs=sorted(refs,key=lambda x:x['path']),meta=[fast(open_pin(q))['meta'] for q in refs]))
    return [dict(seed=u['seed'],id=u['id'],enemy=e,act=u['act'],region=u['region'],n=4,digest=sig(u),history=terms(u))
            for u in candidates(tag) if len(u['menus'])==3 for e in u['target']]
def freeze(phase,questions,prior,anchors,info):
    assert not (JOB/'samples'/phase).exists()
    seeds,actors=prime(prior)
    tasks=[];keys=[];bumped=0
    for row in questions:
        s=row['seed'];name=row['id'];e=row['enemy'];n=row['n']
        u=find(name)
        assert sig(u)==row['digest'] and s==u['seed']
        depth=len(u['menus'])
        assert depth in [1,3]
        for inc in range(100):
            tag=f"rp13b/{phase}/{name}/{inc}"
            pairs=[]
            for k in range(n):
                q,a=makeq(u,[0]*depth,e,'full',tag,k)
                pairs.append(dict(id=name,enemy=e,k=k,key=str(q['key']),actor=a))
            if any(p['actor'] in actors or p['key'] in seeds for p in pairs):continue
            if len({p['key'] for p in pairs})==len({p['actor'] for p in pairs})==n:break
        else:raise RuntimeError(name)
        bumped+=inc
        for p in pairs:actors.add(p['actor']);seeds.add(p['key'])
        keys.extend(pairs)
        moves=[list(p) for p in seq(depth)]
        for i in range(0,len(moves),4):
            tasks.append(dict(id=name,seed=s,enemy=e,g=phase,n=n,arms='N',moves=moves[i:i+4],tag=tag))
    assert len(tasks)==len(set(map(sig,tasks)))
    print('locked',phase,len(tasks),len(keys),'collisions redrawn',bumped,flush=True)
    return put5(files(phase),dict(phase=phase,questions=questions,tasks=tasks,keys=keys,at=now().isoformat(),
        registry=pin(KEYS),prior=[pin(files(p)) for p in prior],anchors=anchors,policy=sha(POLICY),
        hardware=sha(JOB/'stage8b/backend.json'),bumped=bumped,info=info))

def launch(g,n,limit):
    if done(g).exists():
        assert fast(done(g))['lock']==pin(files(g))
        return
    lock=fast(files(g))
    for ref in lock['anchors']+[lock['registry']]+lock['prior']:open_pin(ref)
    assert lock['policy']==sha(POLICY) and lock['hardware']==sha(JOB/'stage8b/backend.json')
    for r in read(JOB/'stage8b/backend.json')['collector'],read(JOB/'stage8b/backend.json')['proof3']:open_pin(r)
    if g not in ('PN','PS','PT'):
        rule=read(RULE)
        for k,h in rule['scripts'].items():assert sha(HERE/k)==h,k
    if g in ('A','B','TA','TB'):
        f=JOB/'model/predictions.json.gz'
        assert lock['info']['predictions']==pin(f) and fast(f)['locked']<=lock['at']
    tasks=lock['tasks']
    gate(2200000000)
    expected=sum(len(t['moves'])*t['n'] for t in tasks)
    at=time.time()
    underway={};checking={};refs={};verified={};c=Counter()
    j=0;progress=0
    print('begin',g,len(tasks),expected,n,now(),flush=True)
    with ProcessPoolExecutor(n,initializer=initializer) as prod,ProcessPoolExecutor(2,initializer=initializer) as readers:
        while j<len(tasks) or underway or checking:
            while len(underway)<2*n and len(checking)<20 and j<len(tasks) and now()<limit:
                gate(2200000000)
                underway[prod.submit(native.process,tasks[j])]=j
                j+=1
            if not (underway or checking):break
            finished,_=wait([*underway,*checking],timeout=10,return_when=FIRST_COMPLETED)
            for result in finished:
                if result in underway:
                    k=underway.pop(result)
                    refs[k]=result.result()
                    checking[readers.submit(audit.verify_one,refs[k])]=k
                else:
                    k=checking.pop(result)
                    r=verified[k]=result.result()
                    assert r['task']==sig(tasks[k])
                    c.update(r.get('counts',{}))
                    if 'partial' in r:c['unresolved']+=1
                    c['physical']+=refs[k]['bytes']+native.paths(tasks[k])[0].stat().st_size if 'partial' not in r else 0
            if c['battles']>=progress:
                print(g,len(verified),len(underway),len(checking),c['battles'],expected,round(time.time()-at,2),
                      c['unresolved'],shutil.disk_usage(ASSET).free,flush=True)
                progress+=200 if g in ('PN','PS','PT') else 2000
    assert len(refs)==len(verified)==j
    summary=dict(at=at,wall=time.time()-at,scheduled=expected,workers=n,lock=pin(files(g)),time=now().isoformat(),
              total=c,n=j,complete=j==len(tasks),refs=[refs[k] for k in range(j)],audit=[verified[k] for k in range(j)])
    dest=done(g) if summary['complete'] else done(g).with_name(f'{g}-incomplete-{time.time_ns()}.json.gz')
    print('end',g,c,summary['wall'],put5(dest,summary),flush=True)
    if not summary['complete']:raise RuntimeError('cutoff')
    if g in ('PN','PS','PT'):
        initializer()
        x=next(k for k in verified if 'partial' not in verified[k])
        t=time.perf_counter()
        assert verified[x]==audit.verify_one(native.process(tasks[x]))
        print('recovery seconds',time.perf_counter()-t,flush=True)

def engineering():
    prior=[]
    pool=list(unique(world_round([unit(u) for u in candidates('pilot')],'pilot13')))
    print('unique',len(pool),flush=True)
    assert len(pool)>=160
    for g in ['PN','PS','PT']:
        if not files(g).exists():
            if g=='PN':
                q=pool[:min(512,len(pool)-48)]
                allocate_tiers(q)
            elif g=='PS':
                q=[dict(v,enemy=tier(v,j,'pilot-single'),n=4) for v in pool[-48:] for j in range(2)]
            else:
                q=triple('trial')
                assert len(q)>=2
            freeze(g,sorted(q,key=lambda v:v['seed']),prior,[pin(roster('trial' if g=='PT' else 'pilot'))],dict(engineering=True))
        launch(g,12,CUTOFF)
        prior.append(g)
if __name__=='__main__':
    if sys.argv[1]=='pilot':engineering()
    else:
        for g in sys.argv[1:]:launch(g,12,CUTOFF)
