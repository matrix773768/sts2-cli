"""Public-domain scan among held-back development openings, no future labels."""
from hardships import *
from source import blocked
from hardrun import observe
def catalogue():
    t=base();w=env()
    import match8 as q
    wanted={v['rank']:v for v in get('declined.gz') if v['issues']!=['withdrawn']}
    held={v['donor'] for v in get('panel.gz')['items']}
    owners=t.owners()
    wanted_rows=t.get(list(wanted))
    view=t.access.load_dev()
    for r in wanted_rows:t.access.require_dev(view,r['entry'],r['donor'])
    chosen=[r for r in wanted_rows if not blocked(r)]
    counts=Counter();count=0
    for idx in range(0,len(chosen),260):
        chunk=chosen[idx:idx+260];data=q.actual(chunk)
        for r in chunk:
            rank=r['rank'];slot=wanted[rank];row=data[r['entry']]
            donor=t.donor(r)
            assert q.sha(q.raw(row['f']))==r['public']
            phase='locked' if donor in held else 'used' if donor in owners else 'development'
            rec=dict(slot,key=t.key(r),donor=donor,phase=phase,public=r['public'],frame=row['f'],prefix=row['request'])
            save(f"newdom/{rank}.gz",rec);count+=1
            counts[phase]+=1
        print(count,counts,flush=True)
    save('supplement.json',dict(n=len(wanted),data=[r['rank']for r in chosen],banned=len(wanted)-len(chosen),breakdown=counts,
        blocked=pin(OUT/'declined.gz'),hold=pin(OUT/'panel.gz')))
def manifest(loss=None,phase='development'):
    selected=set(get('supplement.json')['data'])
    for v in get('declined.gz'):
        k=v['rank']
        if k not in selected or (loss and not set(v['issues'])<=set(loss)):continue
        row=get('newdom/'+k+'.gz')
        if phase=='all' or row['phase']==phase:yield row
def restore(row):
    w=env()
    import scope8
    return scope8.restored(dict(rank=row['rank'],rels=dict(row['frame']['board']['relics']),**identity(row)),row['frame'])
@lru_cache(1)
def pool():
    return {v['rank']:v for v in base().authorized()}
def identity(r):
    v=pool()[r['rank']]
    assert r['key']==base().key(v) and r['public']==v['public']
    return dict(entry=v['entry'],donor=v['donor'])
if __name__=='__main__':catalogue()
