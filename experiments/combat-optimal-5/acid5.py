"""One fixed opening action. Supports only the indicated conditional subtrees."""
from puzzleqa5 import *
from choose5 import public,finish,pool
def proposal(k):
    for i in ['Attack','Skill','Power']:
        if k in pool(i+'Potion'):return i
    raise ValueError(k)
def control(seed0,enc=IDS[4],add=None):
    return dict(seed=seed0,init=True,control=dict(enc=enc,add=add if add is not None else [['Rampage',0],['BattleTrance',0],['Headbutt',0]],potions=['OrobicAcid']))
def open_acid(p,inp,use):
    f=p(**inp)[0]
    assert f['board']['potions']==['OrobicAcid']
    [a]=[j for j,row in enumerate(f['detail'])if row.startswith('DrinkPotion' if use else 'DiscardPotion')]
    y=p(actions=[a])[0]
    b=y['board'];h=b['hand']
    assert not b['potions'] and not y['paid'] and not b['choice'] and h[:5]==f['board']['hand']
    extra=h[5:]
    assert len(extra)==3*use
    return f,a,y,extra
def observe(tag,n):
    p=Probe('g3');table={};counts=Counter();out=[]
    prior=iter(itertools.islice(masters('development'),3800,30000))
    pools={c:pool(c+'Potion')for c in ['Attack','Skill','Power']}
    for i in range(n):
        inp=control(seed(next(prior),0,0))
        f,a,y,extra=open_acid(p,inp,True)
        for (name,items),row in zip(pools.items(),extra,strict=True):
            k=row['kind']
            assert k in items and row['card_type']==name,(name,k)
            assert row['cost_modifiers']==[[0,13]] or k in ['Whirlwind','Cascade'],(k,row)
            counts[k]+=1
            if k not in table:table[k]=row
            else:assert val0(row)==val0(table[k]),(k,row)
        out.append([inp['seed'],[v['kind']for v in extra],sha(raw(y))])
        if i%500==0:print(i,len(counts),now(),flush=True)
    p.close()
    assert set(table)==set(itertools.chain.from_iterable(pools.values()))
    store(f'generated/{tag}/catalog.gz',dict(at=now(),table=table,counts=counts,rolls=out,groups=pools))
    print(n,len(counts),min(counts.values()),len(set(tuple(w[1])for w in out)),now(),flush=True)
def val0(row):
    return [row[k]for k in ('kind','level','base_cost','damage','block','target','cost_modifiers')]
if __name__=='__main__' and sys.argv[1]=='observe':observe(sys.argv[2],int(sys.argv[3]))
