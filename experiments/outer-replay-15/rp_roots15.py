"""One assigned act and one consecutive, hash-chosen window per independently verified origin."""
from lab15 import *
from rp_domains15 import rank
from rp_recover12 import rec,libpath,roster,find,qualify,source,check_prefix,seq,ALL
from rp_query7 import menu_windows,region,endpoint
from rp_pool12 import poolmap,SOURCE
from collections import Counter
import gc

def window(w,slot):
    s,act,d,tag=[slot[k] for k in ('seed','act','depth','role')]
    pairs=menu_windows(w,act)
    candidates=[]
    for j in range(len(pairs)-d+1):
        part=pairs[j:j+d]
        if len({m['floor'] for _,m in part})!=d:continue
        if len({region(r['ov_pre']) for r,_ in part})!=1:continue
        candidates.append((rank('window',tag,s,act,j),j))
    if not candidates:return len(pairs),0,None
    _,j=min(candidates)
    return len(pairs),len(candidates),(pairs[j][0],[m for r,m in pairs[j:j+d]],j)

def build(slot):
    gate(300000000)
    s,tag,act,n=slot['seed'],slot['role'],slot['act'],slot['depth']
    dest=libpath(tag,s)
    if dest.exists():
        assert fast(dest)['slot']==sig(slot)
        return pin(dest)
    started=time.perf_counter()
    gc.disable()
    origin=read(SOURCE/tag/f'{s}.json')
    assert origin['split']==sha(PLAN) and origin['seed']==s
    meta=dict(seed=s,pos=slot['pos'],role=tag,assigned=act,status='technical',terminal=origin['status'])
    db=[]
    if 'file' in origin:
        w=rec(origin['file'],s)['world']
        count,total,choice=window(w,slot)
        seen=[r['ov_pre']['act'] for r in w['rows']]
        meta.update(reached=max(seen,default=0),eligible=count,windows=total)
        if choice is None:
            meta['status']=('unreached' if meta['reached']<act else
                'ended' if meta['reached']==act and origin['status']=='Death' and count<n else 'no_window')
        else:
            row,menus,ordinal=choice
            u=source(s,tag,origin['file'],w,row,menus)
            u.pop('public')
            u.update(id=f'{s}_{tag}_d{n}',kind='d'+str(n))
            assert u['act']==act and len(menus)==n
            assert all(m['history'] in range(4) and m['act']==act for m in menus)
            meta.update(ordinal=ordinal,floors=[m['floor'] for m in menus],region=u['region'],size=len(u['start']['deck']))
            u['target']=[v['enemy'] for v in slot['regions'][u['region']]]
            t=time.perf_counter()
            error=qualify(u)
            meta['qualify_s']=time.perf_counter()-t
            if not error:
                try:
                    hashes=[]
                    for d0 in range(1,n+1):
                        v=dict(u,menus=menus[:d0],tape=u['tape'][:menus[d0-1]['step']])
                        for i,moves in enumerate(seq(d0)):
                            if i%128==0:
                                gate()
                                gc.collect()
                            hashes.append(check_prefix(v,moves))
                    assert len(hashes)==(84 if n==3 else 1364)
                    u['native']=hashes
                except ValueError as exc:
                    error='preflight '+str(exc)[:220]
            if error:meta.update(status='excluded',reason=str(error))
            else:
                meta.update(status='accepted',depth=n,digest=sig(u),nodes=len(hashes))
                db=[u]
    meta['seconds']=time.perf_counter()-started
    print('window',tag,slot['pos'],s,meta['status'],round(meta['seconds'],2),flush=True)
    return put5(dest,dict(db=db,meta=meta,slot=sig(slot)))
def prepare(group):
    p=read(PLAN)
    t=time.perf_counter()
    src=fast(SOURCE/group/'manifest.json.gz')
    slots=[p['slots'][str(r['seed'])] for r in src['items']]
    assert [v['pos'] for v in slots]==list(range(len(slots)))
    if not roster(group).exists():
        refs=list(poolmap(build,slots,min(len(slots),12),CUTOFF,8))
        refs.sort(key=lambda u:fast(open_pin(u))['meta']['pos'])
        meta=[fast(open_pin(q))['meta'] for q in refs]
        put5(roster(group),dict(meta=meta,refs=refs,wall=time.perf_counter()-t,source=pin(SOURCE/group/'manifest.json.gz')))
    meta=fast(roster(group))['meta']
    print('accepted',group,Counter((r['assigned'],r['status']) for r in meta),flush=True)
if __name__=='__main__':
    for role in sys.argv[1:]:prepare(role)
