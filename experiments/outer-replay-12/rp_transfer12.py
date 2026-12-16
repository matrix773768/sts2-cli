"""Separate RP11-style diagnostic. No feedback to training or single-menu inference."""
from domain12 import *
from rp_roots11 import decide_window,prefix,terms,check_prefix,qualify,seq,source,enemies,fast,put5
from rp_pool12 import PLAN,SOURCE,RULE,poolmap
from rp_recover12 import LIB,roster,libpath,rec,candidates
def triple_origin(arg):
    s,pos=arg
    tag='transfer'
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
                u.update(target=enemies(u,'eleven-regional'),id=f'{s}_transfer_d{i}')
                db.append(u)
            if db:meta.update(status='accepted',act=u['act'],region=u['region'])
    return put5(f,dict(meta=meta,db=db))
def transfer_panel():
    f=roster('transfer')
    if not f.exists():
        seeds=read(PLAN)['order']['transfer'][:read(RULE)['count']['transfer']]
        refs=list(poolmap(triple_origin,[(s,i) for i,s in enumerate(seeds)],10,DATA,4))
        put5(f,dict(refs=sorted(refs,key=lambda x:x['path']),meta=[fast(open_pin(q))['meta'] for q in refs]))
    return [dict(seed=u['seed'],id=u['id'],enemy=e,act=u['act'],region=u['region'],n=8,digest=sig(u),history=terms(u))
            for u in candidates('transfer') if len(u['menus'])==3 for e in u['target']]
