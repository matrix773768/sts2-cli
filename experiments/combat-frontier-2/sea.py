"""Prospective coverage beyond the published OP4 matrix."""
from fresh import *
from instrument import build
from trial import execute,peak,ram
Z=W/'seapunk'
published=[0,1,2,4,7,10,22]
extra=[x for x in range(28)if x not in published]
def ticketlist():
    used=set(s for group in groups()for s in group)
    for k in range(1,5):
        p=R.parent/f'sts2-assets/experiment-logs/combat-optimal-{k}/run01/design.json'
        if not p.is_file():continue
        for v in read(p).values():
            if isinstance(v,list):used.update(y[0]for y in v if type(y)==list and y and type(y[0])==int)
    keys=sorted(set(range(120000,150000))-used,key=lambda s:hashlib.sha256(f'f2-sea-lab-v1.{s}'.encode()).digest())
    return keys[:6*span]
def schedule():
    return [(z,a)for z in range(6)for a in sorted(range(28),key=lambda j:hashlib.sha256(f'f2-final-{z}-{j}'.encode()).digest())]
def hp():return [r['root'].split('.',1)[1].rsplit('.',1)[0]for r in roots(8,0)]
def signup():
    ready()
    assert not (D/'LOCK-SEA.json').exists()
    assert len(extra)==21 and len(hp())==12 and set(r['weight']for r in roots(8,0))=={'1/12'}
    assert set(int(r['a'])for r in rows(R/'docs/combat-optimal-4/MATRIX.csv')if int(r['i'])==19 and r['status']=='EXACT')==set(published)
    Z.mkdir(exist_ok=True)
    data=ticketlist()
    dump(Z/'plan.json',dict(utc=now(),hp=hp(),new=extra,published=published,seeds=data,order=schedule()))
    arms=[]
    for step in (1,2,3):
        src=rows(W/f'grid{step}-dev1.csv')
        for m in dict.fromkeys(r['arm']for r in src):
            obs=[r for r in src if r['arm']==m]
            arms.append(dict(step=step,method=m,n=len(obs),R=statistics.mean(float(x['R'])for x in obs),ms=statistics.mean(float(x['ms'])for x in obs),
                worst=max(float(x['R'])for x in obs)))
    save(D/'MESH-PILOT.csv',arms)
    lock('LOCK-SEA',dict(scope='Unpublished normal Seapunk, all 21 missing builds, no scoring before this supplement. Repeated 7 tracked separately. 12 distinct ordered HP pairs per deck. Selective transfer with original D21 and exploratory grid and budget. Separate from the earlier locked tests.',
         proposed='Full D21@13 from unchanged duo2. Seek equal-cell R<=.25 and max<=.75 using conservative bound. Highlight failures even if 20 cells close. Secondary M21 as originally locked. Use a fresh exact reference OP4 kernel, no stored solution. First depth min(19, Nibbits solved depth) then +3 or more if intervals remain. Unfinished exact stages are labeled, never zero.',
         compression='grid3 A21 (width 3, activate first future bonus draw and second true inventory if D10 margin <=1 HP). Same grid D21, D10, D20 and B21 with 2.5 margin as diagnostic. Compare A21 against D21 original for quality and whole cold time on all 21. Test <=.10 mean extra, <=.50 greatest extra, >=2x speed. New cells are a separate robustness study. No replacement of primary actor. All to 24 turns; any positive mass goes to 40, then unresolved. Eight independent public streams per HP, each order reversed, alternate executables, total wall and CPU. Primary sum of wall over all runs; record setup and moves, not independent checking as actor cost.',
         native='360 new masters, 28 matched decks including the 7 old controls. 10080 fresh worlds. Published and excluded cells separated. Original D21 and M21 and actual T-v30, P, new grid3 A21. Secondary transfer test is D21-T settled HP on new 21, positive requires paired 95% lower >0 and net wins>=0. Same procedure and 9999 cluster samples. Show with/without R, deaths, costs. Deadline 07:50 local. Report largest fully completed prefix 6/4/2/1 x60 and any failure. No replacements.',
         safety='Research only. Start T after earlier actors free their slots, up to 4 such processes in aggregate. No archive lookups for actions. Dedicated roots, detailed exceptional receipts. New deck/intent support is controlled only.'),
         [W/'duo2.exe',W/'grid3.exe',W/'grid3.rs',Z/'plan.json',D/'MESH-PILOT.csv',D/'NEW-CELLS.md',D/'MESH.md',D/'LOCK-CACHE.json',D/'LOCK-FRESH.json',R/'docs/combat-optimal-4/ROOTS.csv',R/'docs/combat-optimal-4/MATRIX.csv'])
def validate():
    ready()
    lock=read(D/'LOCK-SEA.json')
    for p in (Z/'plan.json',W/'duo2.exe',W/'grid3.exe'):
        assert lock['sha256'][p.relative_to(R.parent).as_posix()]==digest(p)
    v=read(Z/'plan.json')
    assert v['order']==[list(x)for x in schedule()]and v['new']==extra and v['seeds']==ticketlist()
    return v
def fullhp(a,engine,modes,k):
    hps=hp()[k:k+4]
    path=Z/f'{engine}-{a}-{k}.csv'
    for t in [24,40]:
        if t==40:path=Z/f'{engine}-{a}-{k}-40.csv'
        raw=execute(engine,'flow',8,a,t,13,0,modes,path,','.join(hps))
        data=[];last={};counter={}
        for kind,m,x,y,*r in csv.reader(raw.splitlines()):
            if kind=='COUNTS':
                vals=list(map(int,r));lst=last.get(m,[0]*3);last[m]=vals
                counter[m,x,y]=[j-k for j,k in zip(vals,lst)]
                continue
            assert kind=='SCORE'
            rec=dict(zip('J tail states segments turns bid initial d1 d2 first second tie raw kept tables layers cache memo calls quotes wall cpu'.split(),r,strict=True))
            data.append(dict(a=a,engine=engine,method=m,hp=x+'.'+y,depth=t,**rec))
        assert len(data)==len(modes.split(','))*len(hps)
        for z in data:
            x,y=z['hp'].split('.')
            v=counter.get((z['method'],x,y),[0,0,0])
            z.update(scans=v[0],refines=v[1],decisions=v[2])
        if not any(float(x['tail'])for x in data):break
    print(engine,a,k,t,round(read(path.with_suffix('.run'))['elapsed'],2),flush=True)
    return data
def flow():
    validate()
    stats=[]
    for k in [0,4,8]:
        for a in extra:
            for engine,names in [('duo2','D21,M21'),('grid3','D21,D10,D20,A21,B21')]:
                stats.extend(fullhp(a,engine,names,k))
    save(Z/'flow.csv',stats)
def reference(a,t):
    from op4cache import op,Packed,location
    ready()
    version='k'+str(op.width(a,t))
    exe=location(version)
    assert digest(exe)==read(D/'LOCK-CACHE.json')['sha256'][exe.relative_to(R.parent).as_posix()]
    path=Z/f'exact-{a}-{t}.json'
    if path.exists():
        u=read(path);assert u['sha']==digest(exe)
        return u
    data=[];start=time.perf_counter()
    actor=Packed(version)
    try:
        for num,g in enumerate(op.roots(19)):
            l,u,z,_,_,st,menu,bits=actor.call(int(not num),a,t,g)
            assert not menu
            guard=peak(actor.p)
            print('strict',a,t,num,guard,round(time.perf_counter()-start,1),l==u,flush=True)
            ready(False);assert guard<5.5e9 and ram()>4e9
            data.append(dict(hp='.'.join(map(str,g[1:3])),lo=l,hi=u,residual=z,bits=bits,pre=st[9],options=st[10]))
    finally:actor.close()
    assert [x['hp']for x in data]==hp()
    ok=all(x['lo']==x['hi']and x['residual']=='0' for x in data)
    u=dict(a=a,t=t,sha=digest(exe),elapsed=time.perf_counter()-start,peak=guard,roots=data,closed=ok,when=now())
    dump(path,u)
    return u
def refs(lane,total):
    validate()
    first={int(r['a']):min(19,int(r['t']))for r in rows(R/'docs/combat-optimal-4/MATRIX.csv')if r['i']=='7'}
    for j,a in enumerate(sorted(extra,key=lambda x:(x in (19,18,24),first[x],x))):
        if j%total!=lane:continue
        for t in (first[a],first[a]+3,first[a]+7,first[a]+10):
            if (Z/f'exact-{a}-{t}.json').exists():
                if read(Z/f'exact-{a}-{t}.json')['closed']:break
                continue
            while ram()<8.5e9:
                ready(False);time.sleep(20)
            if now()>'2026-12-30T23:35:00':return
            v=subprocess.run([sys.executable,'-B',__file__,'solve',str(a),str(t)])
            if v.returncode:
                print('unresolved',a,t,v.returncode,flush=True)
                break
            if read(Z/f'exact-{a}-{t}.json')['closed']:break
if __name__=='__main__':
    if sys.argv[1]=='signup':signup()
    elif sys.argv[1]=='flow':flow()
    elif sys.argv[1]=='solve':reference(*map(int,sys.argv[2:]))
    else:refs(*map(int,sys.argv[1:]))
