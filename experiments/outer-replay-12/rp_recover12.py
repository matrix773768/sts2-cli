"""Replay actual prefixes, check the native four-way choice before sampling a battle."""
from domain12 import *
from rp_index12 import *
from rp_roots11 import prefix,source,qualify,check_prefix,decide_window,terms,seq,ALL,endpoint,LIB
from functools import lru_cache

def libpath(tag,s):
    return LIB/tag/(str(s)+'.json.gz')
@lru_cache(12)
def by_world(tag,s):
    v=fast(libpath(tag,s))
    return {u['id']:u for u in v['db']}
def find(name):
    s,tag,_=name.split('_',2)
    return by_world(tag,int(s))[name]
def rotation(a,seed,tag):
    # Spread each lineage across acts, and round-robin lineages within a world.
    bins=defaultdict(lambda:defaultdict(list))
    for x in a:bins[x['line']][x['act']].append(x)
    lines=[]
    for l,parts in bins.items():
        for k,b in parts.items():b.sort(key=lambda x:sig(['priority12',tag,x['prefix']]))
        order=sorted(parts,key=lambda k:sig(['act12',seed,tag,l,k]))
        bag=[]
        for j in range(max(map(len,parts.values()))):
            bag.extend(parts[k][j] for k in order if j<len(parts[k]))
        lines.append((l,bag))
    lines.sort(key=lambda t:sig(['family12',seed,tag,t[0]]))
    for j in range(max([len(v) for _,v in lines]+[0])):
        yield from (v[j] for l,v in lines if j<len(v))
def one(task):
    ref,role,position,limit=task
    gate()
    z=fast(open_pin(ref))
    s=z['seed'];tag=z['tag']
    if role=='restore':tag='test'+tag
    path=libpath(tag,s)
    if path.exists():
        assert fast(path)['request']==list(task)
        return pin(path)
    begin=time.time()
    gc.disable()
    rr={t['index']:t for t in z['trajectories']}
    meta=dict(tag=tag,seed=s,role=role,pos=position,potential=len(z['nodes']),technical=not rr,
        terminal=rr.get(0,{}).get('status'),reached=rr.get(0,{}).get('act'),floor=rr.get(0,{}).get('floor'))
    db=[];out=[];seen=set()
    if role=='held':
        act=1+position%2
        intervals=read(PLAN)['ranges'][str(act)]
        entries=[(k,x) for k,(lo,hi) in enumerate(intervals) for x in z['nodes'] if x['act']==act and lo<=x['floor']<=hi]
        meta.update(assigned=act,intervals=intervals,possible=[sum(i==k for i,_ in entries) for k in range(2)])
    else:
        entries=[(None,x) for x in rotation(z['nodes'],s,tag)]
    windows=set()
    @lru_cache(3)
    def restore(i):
        return rec(rr[i]['ref'],s)['world']
    for window,x in entries:
        if limit and len(db)>=limit:break
        if window in windows or x['input'] in seen:continue
        i=x['owner']
        if len(out)%20==0:
            gate()
            gc.collect()
        w=restore(i)
        r,m=next((r,m) for r,m in menu_windows(w,x['act']) if r['step']==x['step'])
        assert x==dict(node(r,m,w,s),owner=i,line=rr[i]['line'],source=rr[i]['source'])
        u=source(s,role,rr[i]['ref'],w,r,[m],origin=tag,lineage=x['line'])
        u.pop('public')
        u.update(id=f"{s}_{tag}_{x['prefix'][:24]}",kind='single',owner=i,window=window,keys=x)
        reason=qualify(u)
        if not reason:
            try:
                u['native']=[check_prefix(u,[a]) for a in range(4)]
            except ValueError as e:
                reason=str(e)
        out.append(dict(id=u['id'],i=i,step=x['step'],line=x['line'],act=x['act'],window=window,reason=reason))
        if reason:continue
        if window!=None:windows.add(window)
        db.append(u);seen.add(x['input'])
    meta.update(tries=len(out),accepted=len(db),wall=time.time()-begin)
    return put5(path,dict(meta=meta,db=db,audit=out,request=task))
def roster(group):
    return LIB/(group+'.json.gz')
def recover(group,n):
    if roster(group).exists():return
    pilot=group.startswith(('pilot','restore'))
    index=fast(idxset('old' if group=='restore' else group))
    refs=index['refs']
    role=group if group in ('pilot','restore','held','dev') else 'train'
    limits={'restore':12,'pilot':None,'pilot-breed':None} if pilot else read(RULE)['limits']
    pos={s:i for i,s in enumerate(read(PLAN)['order'].get(group,[]))}
    jobs=[]
    for ref in refs:
        seed=int(Path(ref['path']).name.split('.')[0])
        jobs.append((ref,role,pos.get(seed,-1),limits.get(group)))
    t=time.time()
    pubs=list(poolmap(one,jobs,n,LOCK if pilot else DATA,20 if len(jobs)<100 else 100))
    meta=[fast(open_pin(p))['meta'] for p in pubs]
    count=Counter()
    for r in meta:count.update({k:r[k] for k in ('potential','tries','accepted','technical')})
    stats=dict(wall=time.time()-t,workers=n,counts=count,bytes=sum(p['bytes'] for p in pubs))
    print(group,stats,flush=True)
    put5(roster(group),dict(stats=stats,refs=sorted(pubs,key=lambda r:r['path']),meta=meta))
def candidates(group):
    for r in fast(roster(group))['refs']:
        for u in fast(open_pin(r))['db']:yield u
if __name__=='__main__':
    for g in sys.argv[2:]:recover(g,int(sys.argv[1]))
