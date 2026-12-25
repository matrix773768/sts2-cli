"""Sample by original run before looking at P, with an explicit exclusion for kernel panels."""
from context25 import *
from reverse25 import gate,fixtures
def start():
    h=ensure(8e9)
    assert (K/'closed.json').exists()
    rec=read(K/'verdict.json')
    pool,rows=panel();ban={r['world_key'] for r in read(K/'pilot.gz')+read(K/'hold.gz')[:rec['held']]}
    rest=sorted(set(r['world_key'] for r in rows)-ban,key=lambda m:sig(['lethal1.dev',m]))
    dev=set(rest[:128])
    battle_rows=split(rows,1024,dev,'DL25-held')
    held=set(r['world_key'] for r in battle_rows)
    # Keep the full fight reserve disjoint. Prefer donors with enough battles for specialty sampling.
    if len(set(rest)-held-dev)<2300:
        others=sorted(set(rest)-dev,key=lambda m:sig(['DL25-closed',m]))
        for k in range(1300,len(others),100):
            frozen=set(others[:k])|ban
            avail=[r for r in rows if r['world_key']in frozen]
            if min(Counter(cell(r)for r in avail).values())>=1024:
                battle_rows=split(avail,1024,set(),'DL25-held')
                held=set(r['world_key']for r in battle_rows);break
    special=set(rest)-held-dev
    assert not held&dev and not special&(held|dev|ban)
    def order(domain,ms):
        return sorted((r for r in rows if r['world_key']in ms),key=lambda r:sig([domain,r['entry_key']]))
    groups={'dev':order('dev',dev),'eligible':order('spec',special),'whole':battle_rows}
    assert len(groups['eligible'])>=2048
    runtime=nf.runtime('n12')
    tags={p.name:fh(p/'verified.json') for p in (T/'fixed').iterdir() if (p/'verified.json').exists()}
    v=dict(at=now(),disk=h,head=git('rev-parse','HEAD'),branch=git('branch','--show-current'),status=git('status','-sb'),kernel=rec['kernel'],
       prior=fh(K/'closed.json'),reference=runtime,authority=fh(W/'storage-4/closed.json'),panel=fh(B/'verified.json'),fixed=tags,
       groups={k:[emit(DL/(k+'.gz'),q),len(q),len(set(r['world_key'] for r in q))]for k,q in groups.items()},
       fixture=fixtures(),reserved_kernel=len(ban),verifier=nc.KEXE,code=sources(HERE))
    print(v['groups']);emit(DL/'open.json',v)
def init(path,slots):
    global folder
    folder=path;boot(path,slots)
def screen(b,r):
    # This routine reads before-action observations only. Future fight results never leave the audit record as features.
    a=battle(b,dict(eng.P,nframes=True,nshare=True))
    w=a['world'];frames={v['step']:v for v in w['night']};reasons=Counter();root=None;miss=[]
    for z in w['search_log']:
        j=z['step'];pub=frames[j];why,t=gate(pub,z);reasons[why]+=1
        if why=='eligible' and root is None:
            line=nd.path(z,w)
            assert line==w['tape'][j:j+len(line)]
            root=dict(pub=pub,force=w['tape'][:j],target=t,row=r,committed=line)
        if why!='eligible' and int(sig(['off',r['entry_key'],j])[:8],16)%53==0:
            miss.append(dict(pub=pub,tape=w['tape'][:j],why=why))
    return dict(root=root,miss=miss,reasons=reasons,donor_loss=not b['expected']['win'],status=a['status'],
                policy=a['policy_ns'],p_end=w['settled'][0]['hp']if w['settled']else None,full=a['verified'],
                trace=sig(w['tape']),steps=w['steps'],proof=sig(a.get('proof',{})),decisions=len(w['search_log']))
def scan(job):
    m,x,rows=job;source=xp.getdata(x)
    return publish(folder,job,[[i,screen(bound(r,source,x),r)]for i,r in rows])
def gather(folder):
    out=[]
    for m,h in read(folder/'done.json')['files'].items():
        f=folder/'parts'/(m+'.gz');assert fh(f)==h
        out.extend(read(f)['rows'])
    return sorted(out,key=lambda x:x[0])
def run(tag,build,domain,n,workers):
    assert domain in ('dev','eligible')
    if domain=='eligible':assert (DL/'prelock.json').exists()
    rows=read(DL/(domain+'.gz'))[:int(n)]
    if domain=='eligible':assert len(rows)==read(DL/'prelock.json')['sample_first']
    f=spec(tag,build,dict(domain=domain,entries=len(rows),roster=sig(rows),code=fh(HERE/'reverse25.py')))
    launch(f,scan,jobs_for(rows),int(workers),init)
    data=gather(f);roots=[v['root'] for _,v in data if v['root']is not None]
    assert len(rows)==len(data)
    # Balance distinct donors before admitting repeated donors, preserving pre-P row order.
    seen=Counter()
    def rank(t):
        i,r=t;m=r['row']['world_key'];seen[m]+=1;return seen[m],i
    roots=[r for i,r in sorted(enumerate(roots),key=rank)]
    emit(f/'roots.gz',roots)
    print('roster',len(roots),len(seen),len(data),Counter(r['status']for _,r in data) if domain=='dev' else 'frozen')
if __name__=='__main__':
    if sys.argv[1]=='open':start()
    else:run(*sys.argv[1:])
