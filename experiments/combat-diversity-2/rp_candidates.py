"""Outcome-blind OD1 permutations, from the effective all-role pool, not the balanced subset."""
from bank import *
def main():
    safe();gc.disable()
    idx=read(U/'index.json');pool=load(idx['groups']);c1=read(V/'roster.json')
    assert idx['groups']==pin(U/'pool.json') and pool['pricing']==pin(U/'pricing.json')
    rejected={r[0] for r in pool['hold']}
    assert len(rejected)==106 and 2950 in rejected and 14644 not in rejected
    rev=pool['parts'][14644//512];assert 'revised/' in rev['path']
    assert load(rev)['rows'][14644%512]['proposals'][3]['ops'][25][:5]==[4,63,152,72,80]
    with np.load(open_pin(idx['components'])) as f:
        assert set(map(int,np.flatnonzero(f['quarantine'])))==rejected
        assert all(f['native'][:,1]==np.repeat(f['quarantine']==0,4))
    syn=load(c1['groups'])
    assert len(syn)==65430 and len({x[0] for *_,a in syn for x in a})==250882
    assert set(i for i,*_ in syn)==set(range(65536))-rejected
    seen={x['i'] for x in load(read(V/'lock.json')['dispatch'])+read(V/'design.json')['pilot'] if x['arm'] in FOUR}
    selected=[];drop=[];used=set()
    for i,j,k,t in sorted(syn,key=lambda r:digest('OD1',r[0])):
        if i in seen:continue
        hs={t[role][0] for role in [0,2,3]}
        if used&hs:drop.append(i);continue
        selected.append([i,j,k]);used.update(hs)
        if len(selected)>=1580:break
    assert len(selected)==1580
    blocks=defaultdict(list);cache={}
    for i,j,k in selected:blocks[j].append((i,k))
    for j,pairs in sorted(blocks.items()):
        data=load(c1['parts'][j]);assert data['ref']==pool['parts'][j]
        for i,k in pairs:
            gid,ds,arms=data['rows'][k];assert gid==i
            cache[i]=dict(group=i,donors=ds,arms={arm:arms[arm][0:4] for arm in CODES.values()},loc=[j,k])
    order=[cache[i] for i,_,_ in selected]
    print(put(Z/'groups.json.gz',dict(index=pin(U/'index.json'),verified=pin(V/'roster.json'),held=sorted(rejected),
        skipped=drop,old=len(seen),rows=order)),flush=True)
if __name__=='__main__':main()
