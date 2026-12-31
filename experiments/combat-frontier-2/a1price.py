"""Prespecified counterfactual on the first three ordinal blocks. No score fed into the actor."""
from a1verify import *
from trial import peak,ram
from fresh import cells
def partitions():
    costs={(7 if r['i']=='7'else 8,int(r['a'])):float(r['solve_s'])for r in rows(R/'docs/combat-optimal-4/MATRIX.csv')if r['status']=='EXACT'and r['i']in('7','19')}
    assert set(costs)==set(cells)
    # Equalize work and avoid simultaneous 4GB readers where possible.
    lanes=[[],[]]
    for c in sorted(cells,key=costs.get,reverse=True):
        active=min(range(2),key=lambda k:sum(costs[p]for p in lanes[k]))
        lanes[active].append(c)
    return lanes
N=3
experiments=('T','D21','M21','P')
def register():
    cfg=partitions()
    print(cfg)
    p=R.parent/'sts2-assets/experiment-logs/combat-optimal-4/run01/build'
    lock('LOCK-PRICE',dict(predefined=D.name+'/PRICING.md',cells=cells,batches=N,order=cfg,arms=experiments,control='Full OP4 integer engine at original locked depth reduced by elapsed turns. Count incomplete intervals explicitly. All primary comparisons and assignments in LOCK-FRESH unchanged. If the machine cannot finish both queues, report only descriptive diagnostics and complete groups, keep missing cells.',
        common=[(0,4,1),(0,4,2),(1,10,7)],additional7=[(0,4,3),(0,6,1),(1,10,9),(1,12,7),(0,5,1)],
        interpretation='Equal-pair and enemy-specific means. Use exact optimal continuation at death in this separate price, never subtract censored losses from an infinite baseline. 9999 cluster resamples.'),
        [D/'LOCK-FRESH.json',D/'PRICING.md',R/'docs/combat-optimal-4/MATRIX.csv',*[p0 for p0 in sorted(p.glob('k*/dp.exe'))]])
def target(i,a):return U/f'price-{i}-{a:02}.gz'
def cards(i,a):
    j=7 if i==7 else 19
    return next(r for r in rows(R/'docs/combat-optimal-4/MATRIX.csv')if int(r['i'])==j and int(r['a'])==a)
def readyset(i,a):
    return all(names(z,i,a)[1].is_file()for z in range(N))
def narrow(h,v,x,y):
    low=max(F(0),F(x)-F(v)) if v!='inf'else F(0)
    hi='inf' if y=='inf'else str(F(y)-F(h))
    assert hi=='inf'or F(hi)>=low
    return [str(low),hi]
def label(i,a):
    ready()
    p=target(i,a);log=p.with_suffix('.ok')
    if log.exists():
        assert read(log)['sha']==digest(p)
        return
    plan=load()
    assert readyset(i,a)
    cfg=cards(i,a);t=int(cfg['t'])
    stamp=time.perf_counter();proof=read(D/'LOCK-PRICE.json')
    version='k'+str(op.width(a,t))
    exe=op.K/f'build/{version}/dp.exe'
    assert proof['sha256'][exe.relative_to(R.parent).as_posix()]==digest(exe)
    events=[];books={};words={};seeds=[];incomplete=0
    idmap={};pids=[]
    with closing(op.Lab())as lab,closing(Script(i,a,['D21']))as act:
        for z in range(N):
            assert verify_batch(lab,plan,z,i,a)
            pids.append(digest(names(z,i,a)[1]))
            streams=[unpack(tag(c,z,i,a))for c in 'TDP']
            for (s,n),(_,n1,tdata),(_,n2,ddata),(_,n3,pdata)in zip(tickets(plan,i,a,z),*streams,strict=True):
                assert n==n1==n2==n3
                seeds.append(s)
                for m,y in dict(T=tdata,**ddata,**pdata).items():
                    frames=lab(seed=n,init=True,actions=y['tape'])
                    counter=collections.Counter()
                    g,lost,hist=op.replay(n,frames,counter)
                    k=0
                    for idx,(off,st,path,fee)in enumerate(hist):
                        h=vector(k,st)
                        ref=(max(1,t-k),st)
                        state=idmap.setdefault(ref,len(idmap))
                        menu=[]
                        if m=='T':
                            q=tdata['quotes'][idx];menu=[word4(x)for x in menu4(a,q)]
                            assert menu[q['j']]==word4(path)
                            proposal=act.costs(h)['D21'][0]
                        else:proposal=path
                        events.append((s,m,idx,k,off,state,word4(path),fee,menu,word4(proposal),counter['death']))
                        k+=int(path[-1]=='E')
    assert len(seeds)==len(set(seeds))==N*span
    print('before',i,a,len(idmap),len(events),round(time.perf_counter()-stamp,2),flush=True)
    with closing(op.DP(version))as oracle:
        high=0
        for num,((depth,st),idx)in enumerate(idmap.items()):
            assert num==idx
            g,h,b,e,d=st
            lo,hi,_,path,c,stc,menu,_=oracle.call(int(not num),a,depth,g,b,h,e,d,True)
            assert set(menu)==set(op.segments(a,g,h,e,d))
            if not num%60:
                ready(False)
                assert ram()>4e9 and peak(oracle.p)<5.5e9
            high=max(high,peak(oracle.p))
            books[num]=[depth,st,lo,hi,word4(path)]
            words[num]={word4(k):v for k,v in menu.items()}
    rr=[]
    for s,m,idx,k,off,q,w,c,menu,f,dead in events:
        depth,st,lo,hi,opt=books[q]
        book=words[q]
        assert book[w][0]==c
        left=narrow(lo,hi,*book[w][1:])
        rc=narrow(lo,hi,*book[f][1:])
        miss=None
        if menu:
            L=min(F(book[v][1])for v in menu)
            H=min((F(book[v][2])if book[v][2]!='inf'else math.inf)for v in menu)
            miss=narrow(lo,hi,str(L),str(H))
        if any(x and x[0]!=x[1]for x in (miss,left,rc)):incomplete+=1
        rr.append([s,m,idx,k,off,q,w,c,f,dead,left,miss,rc])
    data=dict(i=i,a=a,t=t,tickets=seeds,words=list(books.values()),rows=rr)
    with gzip.open(p,'xb',compresslevel=2)as z:z.write(orjson.dumps(data))
    assert len(orjson.loads(gzip.open(p).read())['rows'])==len(events)
    dump(log,dict(utc=now(),sha=digest(p),arms=experiments,n=len(seeds),states=len(idmap),events=len(events),
        elapsed=time.perf_counter()-stamp,inputs=pids,peak=high,ambiguous=incomplete,engine=digest(exe)))
    print('saved',i,a,len(rr),incomplete,high,round(time.perf_counter()-stamp),flush=True)
def run(lane):
    ready()
    queues=read(D/'LOCK-PRICE.json')['plan']['order'][lane]
    stop=datetime.datetime.fromisoformat('2026-12-30T23:35:00+00:00')
    while queues and datetime.datetime.now(datetime.timezone.utc)<stop:
        ready(False)
        available=ram()
        for i,a in queues:
            p=target(i,a)
            if p.with_suffix('.ok').is_file():
                assert digest(p)==read(p.with_suffix('.ok'))['sha']
                break
            if available<max(7e9,6e9+float(cards(i,a)['peak_MB'])*1e6)or not readyset(i,a):continue
            v=subprocess.run([sys.executable,'-B',__file__,'label',str(i),str(a)])
            assert v.returncode==0,(i,a)
            break
        else:
            time.sleep(100)
            continue
        queues.remove([i,a])
    print('pending',queues,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='register':register()
    elif sys.argv[1]=='label':label(*map(int,sys.argv[2:]))
    else:run(int(sys.argv[1]))
