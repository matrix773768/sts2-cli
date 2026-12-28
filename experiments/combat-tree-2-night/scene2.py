"""Read turn summaries from a fixed native tape, outside the policy process."""
from highbank import *
import re
def turns(r,v,probe=None):
    if v['arm']=='P':
        b=r['prefix'];seq=probe(seed=b['seed'],prefix=b['prefix'],init=True,actions=v['tape'])
        assert [sha(raw(f))for f in seq]==v['projection']
        pairs=list(zip(seq,v['tape'],seq[1:]))
    else:
        steps=v['steps']
        pairs=list(zip([r['frame']]+[s['frame']for s in steps[:-1]],[s['index']for s in steps],[s['frame']for s in steps],strict=True))
    data={}
    for f,t,n in pairs:
        b=f['board'];q=b['turn']
        row=data.setdefault(q,dict(hp=b['hp'],player=b['powers'],enemies=[e['hp']for e in b['enemies']],incoming=[e.get('attack')for e in b['enemies']],
               actions=[],fee=0,intent=[e['intent']for e in b['enemies']]))
        d=f['detail'][t];a=re.search('hand_idx: ([0-9]+)',d)
        if a:
            c=b['hand'][int(a[1])]
            u=re.search(r'target: Some\((.+)\)',d)
            d=c['kind'].replace('Ironclad','')+('+'if c['level']else '')+('.'+u[1]if u else'')
        row['actions'].append(d if len(d)<45 else d[:44])
        row['fee']+=sum(max(0,x-y)for x,y in n['paid'])
    assert sum(e['fee']for e in data.values())==v['paid']
    return data
def show(keys='0_7',arms='P,Tree'):
    f=fresh();projector()
    import gates8
    with closing(gates8.Probe('g3'))as p:
        for k in keys.split(','):
            for a in arms.split(','):
                s=get('natural-price/'+k+'.gz'if a=='P'else ('across'if a in ['Tree','Leaf']else 'season')+'/'+k+'-'+a+'.gz')
                t=turns(f[k],s,p)
                for i,r in t.items():print(k,a,i,r['hp'],r['enemies'],r['fee'],' '.join(r['actions']))
if __name__=='__main__':show(*sys.argv[1:])
