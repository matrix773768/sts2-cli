"""Read-only by default. Checkpoint receipts refer to all pending cells by assignment index."""
from local9 import *
def state(tag):
    key=read(OUT.parent/f'{tag}-assignment.json')
    p=OUT/tag
    assert key['allocation']==digest(p/'allocation.json') and key['freeze']==digest(p/'freeze.json')
    assert key['manifest']==digest(p/'plan.csv')
    seen={(d.name,f.stem)for d in (p/'fixed').glob('*')for f in d.glob('*.gz')}
    items=read(p/'allocation.json')['items']
    missing=[[i['n'],''.join(a for a in i['order'] if (a,i['slot'])not in seen)]for i in items]
    pending=[v for v in missing if v[1]]
    gaps=[]
    for f in (p/'failures').glob('*gz'):
        x=read(f);gaps.append([x['slot'],x['arm'],f.name])
    cells=Counter(i['cell'] for i in items if ('E',i['slot'])in seen)
    nat=[(arm,i)for arm in ['P2','E']for i in range(read(p/'freeze.json')['natural'])if not (p/f'natural/{arm}/{i:03}.gz').exists()]
    job=next((x for ok,x in [(pending,'panel9 fixed'),(nat,'panel9 natural'),(True,'review9 check') ]if ok))
    return dict(at=now(),tag=tag,pins=key,files=len(seen),cells=cells,complete=len(items)-len(pending),pending=pending,naturalPending=nat,
       failed=gaps,space=watch(),next_when_idle=f'python -B -X utf8 experiments/combat-tree-9/job9.py {job} {tag}')
if __name__=='__main__':
    x=state(sys.argv[1])
    if '--record' in sys.argv:save(f'checkpoints/{time.time_ns()}.json',x)
    print(x['at'],x['complete'],x['cells'],x['files'],x['failed'][:2],x['pending'][:1],len(x['naturalPending']),x['space'],x['next_when_idle'])
