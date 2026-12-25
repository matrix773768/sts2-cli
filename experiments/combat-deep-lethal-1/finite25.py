"""Cold full-tree optimizer. Prior is the uniform distribution over physical permutations.
No access to the realized condition. Unresolved branches keep lower and upper bounds.
"""
from cold_lethal import *
from functools import lru_cache
class Node:
    __slots__='mask','n','edges','labels','turn','hp','enemy','code','best','upper','actions','pos'
def parse(tree):
    seq=tree['data'];menus=tree['menus'];i=0;physical=0
    def rec():
        nonlocal i,physical
        a=Node();a.pos=i;a.mask,w=seq[i:i+2];i+=2
        a.n=a.mask.bit_count();assert a.n>0
        a.edges={};a.actions={}
        if not w:
            a.code=seq[i];i+=1
            ok=a.code>0
            a.best=(a.n*ok,a.n*max(0,a.code),0,0);a.upper=a.n*int(a.code!=0)
            return a
        a.code=None;key,a.turn,a.hp,a.enemy=seq[i:i+4];i+=4
        a.labels=menus[key]
        assert len(set(a.labels))==len(a.labels)
        for _ in range(w-1):
            j,n=seq[i:i+2];i+=2
            assert j not in a.edges and 0<=j<len(a.labels)
            children=[rec()for _ in range(n)];mask=0
            for z in children:assert not mask&z.mask;mask|=z.mask
            assert mask==a.mask
            a.edges[j]=children;physical+=a.n
            a.actions[j]=combine(a,j,[c.best for c in children])
        a.best=max(a.actions.values(),default=(0,0,0,0))
        a.upper=max((sum(y.upper for y in c)for c in a.edges.values()),default=0)
        return a
    root=rec();assert i==len(seq) and root.mask==(1<<tree['cases'])-1
    assert physical==tree['steps']or tree['fail'][5]
    def check_moves(u):
        if u.code is not None:return
        assert u.turn in (root.turn,root.turn+1)
        excluded={j for j,label in enumerate(u.labels) if (u.turn>root.turn and label=='EndTurn')or label.startswith(('DrinkPotion','DiscardPotion'))}
        assert set(range(len(u.labels)))-set(u.edges)<=excluded
        for group in u.edges.values():
            for c in group:check_moves(c)
    check_moves(root)
    return root
def combine(z,j,values):
    t=[sum(v)for v in zip(*values)]
    t[2]-=z.n*int(z.labels[j].startswith(('DrinkPotion','DiscardPotion')))
    t[3]-=z.n
    return tuple(t)
def prefix(root,line):
    def rec(z,i):
        if i==len(line):return z.best
        if z.code is not None or line[i]not in z.edges:return None
        j=line[i]
        vs=[rec(c,i+1)for c in z.edges[j]]
        if None in vs:return None
        return combine(z,j,vs)
    return rec(root,0)
def profile(a,t):
    seq=a['submission']['committed']or [a['submission']['lead']]
    menu=[tuple(q['actions'])for q in a['options']]
    slates=set(menu+[tuple(seq)])
    assert all(len(v)>0 for v in slates)
    def hits(qs):
        data=[prefix(t,line)for line in qs];data=[x for x in data if x is not None]
        return max(data,default=(0,0,0,0))[:2]
    return dict(initial=seq,chosen=prefix(t,seq),pool=hits(menu),inclusive=hits(slates),n=len(menu))
def load_case(folder,x):
    f=folder/'trees'/x['path'];assert fh(f)==x['sha']
    a=read(f);tr=a['tree'];t=parse(tr);assert a['case']['k']==x['k']
    assert tr['steps']==x['steps']and tr['fail']==x['unresolved']
    assert a['P']['submission']['public']==a['W']['submission']['public']
    return a,t
def census(tag):
    f=D/tag;catalog=read(f/'catalog.json');result=[];counts=Counter()
    for x in catalog:
        a,t=load_case(f,x)
        c=not any(x['unresolved']);k=x['k']
        label='all' if t.best[0]==t.n else 'none' if t.upper==0 else 'partial' if t.best[0]==t.upper else 'open'
        counts[k,c,label]+=1
        arms={name:profile(a[name],t) for name in ('P','W')}
        result.append(dict(x=x,best=t.best,upper=t.upper,n=t.n,arms=arms,complete=c,label=label))
    record(f/'census.gz',result);print('counts',counts)
    for k in sorted(set(x['k']for x in catalog)):
        rows=[z for z in result if z['x']['k']==k and z['complete']and z['best'][0]]
        def matches(z,a,field):return z['arms'][a][field] and z['arms'][a][field][:2]==z['best'][:2]
        print(k,len(rows),{a:[sum(bool(matches(z,a,field))for z in rows)for field in ('pool','inclusive','chosen')]for a in ('P','W')})
        print('gapIDs',[(z['x']['i'],z['x']['deck'],z['best'][:2],z['arms']['P']['chosen'][:2] if z['arms']['P']['chosen']else None)for z in rows if not matches(z,'P','chosen')][:10])
if __name__=='__main__':census(sys.argv[1])
