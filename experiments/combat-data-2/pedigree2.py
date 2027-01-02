"""Only identity registries and authorized training metadata before intake."""
from contract2 import *
import csv
PART=P/'design/partition.json.gz'
STOCK=D/'stock.json'
PANEL=L/'combat-a1-eb-panel-1/run01/registry.json'
TREE=L/'combat-tree-8-night/run01/registry.json'
PINS={PART:'b022750a387038c366991a3ddc791b7b718ca86ab7cb1d05be0945fd45f6739b',
    STOCK:'82eb024e2170d3eef195d71bba71d67b6b0af44e9603dcb9699122b623e553ef',
    TREE:'89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78',
    PANEL:'aa91fcffaff8d6a47f7de97e7add898c768acf91b9b681ed4b3ae2fc6a151c8c'}
def domains():
    for p,h in PINS.items():assert digest(p)==h
    os.chdir(R);sys.path.insert(0,str(E.with_name('combat-a1-eb-panel-1')))
    import identity1 as ids
    panel=read(PANEL);deny,_=ids.audit_deny(panel,L/'combat-night-20261224/run01/roles.gz')
    for z in panel['plan']:deny.update(ids.four(z))
    tree=read(TREE)
    assert len(deny)==tree['oldAliases']
    for worlds in tree['worlds'].values():
        for z in worlds:deny.update(ids.four(z))
    split=list(csv.DictReader((R/'docs/combat-frontier-10/SPLIT.csv').open(encoding='utf-8-sig')))
    assert len(split)==192
    for r in split:
        z=tree['worlds']['dev'][int(r['i'])]
        assert ids.four(z)<=deny and sig(sorted(map(str,z.values())))==r['aliases']
    part=read(PART);fresh=set(part['roles']['fresh'])
    seen=set();blocked=[];accepted={}
    for z in part['canon']:
        s=z['seed'];keys=ids.four(z)
        if s not in fresh:deny.update(keys)
    for z in part['canon']:
        s=z['seed'];keys=ids.four(z)
        if s not in fresh:continue
        assert keys==ids.four(ids.remap(s))
        if len(keys)!=4 or keys&seen or keys&deny:blocked.append(s);continue
        accepted[s]=sha(z['master'].encode());seen.update(keys)
    print('checked',len(deny),len(accepted),len(blocked))
    assert len(accepted)+len(blocked)==len(fresh)==64000
    return accepted,dict(protected=len(deny),protect_sha=sig(sorted(deny)),denied_seeds=blocked,
        seen=len(seen),input={str(p.relative_to(ROOT)):h for p,h in PINS.items()})
def run():
    guard(100*10**6)
    approved,pins=domains()
    stock=read(STOCK)
    path=checked(stock['release'])
    assert path==P/'catalog/release.json'
    sys.path.insert(0,str(E.with_name('combat-td-1')))
    from dataset import Dataset
    from library import split
    import numpy as np
    v=Dataset(verify=True)
    f=v.fights
    mask=(f['source']==v.number('source','fresh'))&(f['policy']==v.number('policy','P0'))&(f['split']==v.number('split','train'))&np.isin(f['group'],[v.number('group',m)for m in ('Elite','Boss')])
    counts=Counter();keys=set();use={};rejected=Counter();seen=set()
    for j in np.flatnonzero(mask):
        x=f[j];s=int(x['seed']);cell=str(x['act'])+v.label('group',x['group'])
        assert split(s)=='train'
        counts[cell+('/C' if x['n'] else '/zero')]+=1
        if s not in approved:rejected[cell]+=1;continue
        assert (s,int(x['shard']),int(x['ordinal']))not in keys
        keys.add((s,int(x['shard']),int(x['ordinal'])))
        u=use.setdefault(s,[approved[s],[]]);u[1].append([int(j),int(x['shard']),int(x['ordinal']),cell])
        if x['n']:seen.add(s)
    print('fresh',counts,len(seen),'blocked',rejected,len(use),stamp(),flush=True)
    assert counts['2Boss/C']==24628 and counts['2Elite/C']==38468
    freeze(W/'eligible.gz',dict(pins=pins,registry=stock['release'],counts=counts,blocked=rejected,seeds=use))
    print('closed',digest(W/'eligible.gz'),cpu())
