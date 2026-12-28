"""Restrict ordinary tickets to exactly the deep menus on which every arm closed."""
from samples5 import *
def align():
    plan=get('high/plan.gz');keys=[k for v in plan['parts']for k in v]
    other=get('g1all/plan.gz')
    assert keys==[k for v in other['parts']for k in v][:len(keys)]
    query={};cost=[0,0]
    for b in other['parts'][:20]:
        v=get(f'g1all/{b[0]}.gz')
        for i,r in zip(v['ids'],v['records'],strict=True):
            cost[0]+=r['ns']
            for root in r['roots']:
                query[i,root['h'][0]]=root
    c=Counter()
    for part in plan['parts']:
        v=get('high/%s.gz'%part[0])
        for i,deep in zip(v['ids'],v['records'],strict=True):
            cost[1]+=deep['ns']
            for b in deep['roots']:
                old=query[i,b['h'][0]]
                assert b['s']==old['s'] and b['h']==old['h']
                if any(-1 in z[12:]for z in b['acts']):continue
                for a,z in zip(b['acts'],old['acts'],strict=True):
                    assert a[:12]==z[:12] and -1 not in z[12:]
                    c['tickets']+=len(a[12:])
                    c['save']+=sum(z[12:])-sum(a[12:])
                    c['distinct']+=int(z[12:]!=a[12:])
    parts=[]
    for part in get('data/deep/parts.json')['parts']:
        x=get(f'data/{part}.gz')
        for _,_,i,j,_,_,a in x['meta']:
            for row,z in zip(a,query[i,j]['acts'],strict=True):
                assert z[0]==row[0] and z[3]==row[1] and not row[6]
                row[5]=z[12:]
        q=part.replace('deep/','twin/')
        save(f'data/{q}.gz',dict(**{**x,'shelf':'g1all'}))
        assert save(f'data/{q}.bin',(OUT/f'data/{part}.bin').read_bytes())==x['binary']
        parts.append(q)
    print(cost,c,cost[1]/cost[0])
    save('data/twin/parts.json',dict(parts=parts,cost=cost,differences=c))
if __name__=='__main__':align()
