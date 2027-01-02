"""Secondary extension, only after exhaustion of approved Elite/Boss entrances.
One uniformly hash-ranked physical fight per training ancestor. Never stratify on survival or C count.
"""
from sources2 import *
from concurrent.futures import ThreadPoolExecutor
from extra2 import donors

def candidates():
    sys.path.insert(0,str(E.with_name('combat-td-1')))
    import numpy as np
    from dataset import Dataset
    db=Dataset(verify=True)
    pool,_=donors()
    f=db.fights
    mask=(f['source']==db.number('source','fresh'))&(f['policy']==db.number('policy','P0'))&(f['split']==db.number('split','train'))&(f['group']==db.number('group','Ordinary'))&(f['act']==2)
    rows=defaultdict(list);skip=Counter()
    for index in np.flatnonzero(mask):
        x=f[index];s=int(x['seed']);room=db.label('room',x['room'])
        assert room in ('Normal','Weak')
        if s not in pool:skip[room]+=1;continue
        rows[s].append(dict(seed=s,id=int(index),ordinal=int(x['ordinal']),shard=int(x['shard']),src='fresh-ordinary',cell='2'+room,donor=pool[s]))
    assert int(mask.sum())==196127
    layers=defaultdict(list)
    for s,battles in rows.items():
        x=min(battles,key=lambda t:sig(['data2-ordinary',t['donor'],t['id']]))
        layers[x['cell']].append(x)
    ordered=[q for couple in zip_longest(*[sorted(v,key=lambda row:sig(['data2-first',row['donor']])) for _,v in sorted(layers.items())])for q in couple if q]
    assert len(ordered)==len(rows)
    return ordered,dict(scope='Only original fresh/P0/train. Each eligible ancestor contributes exactly one uniformly hash-ranked second-act ordinary entrance. Alternate Normal and Weak while both remain. No label or result filters.',
        eligible=sum(map(len,rows.values())),reserved=skip,assigned=Counter(q['cell']for q in ordered),prior=digest(W/'intake.json'),
        fathers={k:len(v)for k,v in rows.items()},plan=read(W/'plan.json')['plan'])
def extract(part):
    k,rows=part
    batch=parent(k)
    return [(x['id'],zlib.compress(raw(source(x,*batch)),3))for x in rows]
def run(mode='cache'):
    guard(850_000_000)
    assert mode=='cache'
    # Exhaustion is counted by assigned original entries, including unresolved ones.
    need={'ready':64086,'act1':114930,'history':49062}
    reached=defaultdict(int)
    for path in (W/'runs').iterdir():
        if not (path/'final.json').exists():continue
        spec=read(path/'open.json')['spec']
        if not spec['publish']:continue
        k=spec['source'];reached[k]=max(reached[k],read(path/'final.json')['idx'])
    assert all(reached[k]==n for k,n in need.items())
    start=elapsed();rows,meta=candidates()
    freeze(W/'ordinary-roster.gz',dict(meta=meta,rows=rows))
    groups=defaultdict(list)
    for x in rows:groups[x['shard']].append(x)
    print(len(rows),len(groups),meta['reserved'],meta['assigned'],flush=True)
    data={};files=[]
    with ThreadPoolExecutor(5)as executor:
        for i,block in enumerate(executor.map(extract,groups.items())):
            if i%800==0:
                print(i,len(data),round(elapsed()-start,1),flush=True)
                guard(600_000_000,2000)
            data.update(block)
    assert len(rows)==len(data)
    for i in range(0,len(rows),256):
        b=bytearray();lookup=[]
        for v in rows[i:i+256]:
            record=data.pop(v['id'])
            lookup.append([len(b),len(record),sha(record)]);b.extend(record)
        p=W/'sourceO'/f'{i//256}.bin'
        if not p.exists():put(p,b)
        assert digest(p)==sha(b)
        files.append(dict(path=p.name,sha=sha(b),rows=lookup))
    publish(W/'ordinary.json',dict(base='sourceO',items=len(rows),files=files,contract=digest(W/'ordinary-roster.gz'),stamp=stamp(),seconds=elapsed()-start))
    print(len(rows),elapsed()-start,physical(W/'sourceO'),stamp())
