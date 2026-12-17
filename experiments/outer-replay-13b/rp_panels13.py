"""Single fixed slot. Public metadata and native receipt checks precede all model scores."""
from lab13b import *
from rp_recover12 import *
from rp_fights13 import triple,allocate_tiers,unique,world_round,unit,freeze,files,done,launch,rank
from rp_sources13 import make
from collections import Counter
from functools import lru_cache

def assigned(task):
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
        entries=[(k,x) for k,(lo,hi) in enumerate(intervals) for x in z['nodes'] if k==(position//2)%2 and x['act']==act and lo<=x['floor']<=hi]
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

def panels():
    rules=read(RULE)
    for k in ['held','transfer']:make(k,rules['count'][k],8)
    index('held',8)
    order=read(PLAN)['order']['held'][:rules['count']['held']]
    parts={int(Path(f['path']).name.split('.')[0]):f for f in fast(idxset('held'))['refs']}
    f=roster('held')
    if not f.exists():
        tasks=[(parts[s],'held',i,None) for i,s in enumerate(order)]
        pubs=list(poolmap(assigned,tasks,8,CUTOFF,40))
        put5(f,dict(refs=sorted(pubs,key=lambda p:p['path'])))
    held=[];slots=[]
    for ref in fast(f)['refs']:
        a=fast(open_pin(ref))
        m=a['meta'];i=m['pos']
        assert m['seed']==order[i] and len(a['db'])<=1
        slots.append(dict(m,window=(i//2)%2,audit=a['audit']))
        for u in a['db']:
            q=unit(u)
            assert q['window']==(i//2)%2 and u['act']==1+i%2 and all(u['native'])
            enemies=[min(ALL[u['region']][j:j+3],key=lambda e:rank('held',[q['seed'],e])) for j in (0,3)]
            held.append(dict(q,enemies=enemies,n=4))
    trees=triple('transfer')
    meta=fast(roster('transfer'))['meta']
    assert len(slots)==len(order) and len(meta)==rules['count']['transfer']
    assert len(held)==len(set(q['seed'] for q in held))
    panel=dict(held=held,transfer=trees,slots=slots,triple_meta=meta,rule=pin(RULE),single=pin(f),tree=pin(roster('transfer')))
    print('held',len(held),Counter(r['act'] for r in held),'trees',len(trees)//2,flush=True)
    dest=JOB/'design/unscored.json.gz'
    if dest.exists():assert fast(dest)==panel
    else:put5(dest,panel)
def supplement():
    rules=read(RULE)
    add=rules['sizes'][-1]-11996
    assert add>0
    make('train',rules['count']['train'],12)
    if not files('K1').exists():
        members=TWELVE/'results/membership.json.gz'
        assert sha(members)==read(TWELVE/'results/manifest.json')['membership.json.gz']
        old={v['input'] for v in fast(members) if v['pool'] in ('Natural-Card','dev')}
        fresh=list(unique(world_round([unit(u) for u in candidates('train')],'N'),old))
        take=fresh[:add]
        allocate_tiers(take)
        print('train',len(take),len(fresh),len(set(q['seed'] for q in take)),flush=True)
        assert len(take)>=add*.9
        freeze('K1',sorted(take,key=lambda x:(x['seed'],x['id'])),['PN','PS','PT'],
               [pin(roster('train')),pin(RULE)],dict(before=len(fresh),target=add,selected=len(take)))
    launch('K1',12,CUTOFF)
if __name__=='__main__':
    gate(2200000000)
    if sys.argv[1]=='train':supplement()
    else:panels()
