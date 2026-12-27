
"""Find a conditional strategy within 2 HP, independently of rolling prices.
On each rung only unresolved items are expanded. Never import a live decision."""
from rival8 import duel,subject,worker8,NS,read,Z,save,sys,preflight,INF,timestamp,Counter
# depth, keys, single reveal rows, saturation (HP), upper search tolerance, upper keys
TIERS=[
    [2,1300,128,32*10**9,62500000,750],
    [5,11800,460,48*10**9,3000000,5200],
    [9,74000,1600,64*10**9,2000,24000],
    [13,240000,4096,128*10**9,1000,90000],
]
def run(tag,label,tier,base='all',stop='650'):
    tier=int(tier)
    preflight()
    source=read(Z/'stops/stops21.gz')
    q={i:v for i,v in enumerate(source['stops'])if not v['q']and v['constraint']=='open'}
    assert len(q)==len(set(v['id']for v in q.values()))==144
    if base=='stress':
        q={i:source['stops'][i]for i in (283,481,511,512)}
    else:assert base=='all'
    indexes={}
    for i,v in q.items():
        indexes[i]=dict(lo=0,hi=INF,cost=0,origin=None,signed=False,first=None,when=None)
    for level in range(tier):
        for i,x in indexes.items():
            if x['signed']:continue
            v=read(Z/f"duel/{label}/{level}/{i}.gz")
            assert v['tag']==tag and v['stop']==q[i]['id']and v['cfg']==TIERS[level]
            x.update(v['ledger'])
    at=NS();cnt=0;seen=Counter();last=at;total=0
    with worker8(tag)as u:
        for i,v in q.items():
            t=indexes[i]
            if t['signed']:continue
            path=Z/f'duel/{label}/{tier}/{i}.gz'
            if path.is_file():
                row=read(path)
                assert row['stop']==v['id']and row['tag']==tag and row['cfg']==TIERS[tier]
                t.update(row['ledger']);continue
            if NS()-at>float(stop)*1e9:break
            y=duel(u,v,TIERS[tier])
            assert y['unit']==10**9 and 0<=y['lo']<=y['hi']
            t['cost']+=y['elapsed']
            t['lo']=max(t['lo'],y['lo'])
            if y['hi']<t['hi']:
                t.update(hi=y['hi'],origin=tier)
                if t['first']is None:t['first']=t['cost']
            assert t['lo']<=t['hi']
            t['signed']=t['hi']-t['lo']<=2*10**9
            if t['signed']:t['when']=t['cost']
            y.update(tag=tag,i=i,stop=v['id'],rank=v['rank'],source='stops21',ledger=t)
            save(path,y)
            seen['within'if t['signed']else'wide'if t['hi']!=INF else'unbound']+=1
            total+=y['count'];cnt+=1
            if NS()-last>15e9 or cnt%32==0:
                last=NS();print(tier,i,cnt,seen,total,round((last-at)/1e9,2),timestamp(),flush=True)
    print(tier,cnt,seen,total,round((NS()-at)/1e9,2),timestamp(),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
