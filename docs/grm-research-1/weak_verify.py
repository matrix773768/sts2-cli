"""Portable NumPy verifier. Independently enumerate labeled trees, re-evaluate and verify VM records."""
from lab import *
import itertools,functools
from cpu import run
H=D/'weak'
@functools.lru_cache(None)
def grammar(fields):
    if len(fields)==1:return (fields[0],)
    vocab=set()
    for n in range(1,len(fields)):
        for p in itertools.combinations(fields,n):
            r=tuple(i for i in fields if i not in p)
            for u,v in itertools.product(grammar(p),grammar(r)):
                vocab.add((2,u,v))
                if fields[0]not in p:continue
                for k in (0,1):
                    expanded=[]
                    for t in (u,v):
                        if type(t)==tuple and t[0]==k:expanded.extend(t[1:])
                        else:expanded.append(t)
                    vocab.add((k,*sorted(expanded,key=repr)))
    return tuple(sorted(vocab,key=repr))
def lookup(tree,records,selection):
    if type(tree)==int:return records[:,selection[:,tree]]
    a=lookup(tree[1],records,selection)
    for expr in tree[2:]:
        b=lookup(expr,records,selection)
        if tree[0]==0:a=a+b
        elif tree[0]==1:a=a*b
        else:a=np.clip(a-b,0,None)
    return a
def structure(t,cols=None):
    if type(t)==int:return t if cols is None else cols[t]
    z=[]
    for r in t[1:]:
        v=structure(r,cols)
        if type(v)==tuple and v[0]==t[0] and t[0]!=2:z.extend(v[1:])
        else:z.append(v)
    return (t[0],*(z if t[0]==2 else sorted(z,key=repr)))
def build():
    raw0=unpack(H/'training.gz')
    anchors=[(q,np.array(x,np.int32),y)for s,q,(u,x),y in raw0 if q[1]<0 and q[2]<0 and s==0]
    ps=js('weak-input.json')['roles']
    modes=list(itertools.product(range(2),itertools.permutations(range(4))))
    g0=min(q[4]for q,_,_ in anchors)
    obs=defaultdict(list)
    for q,x,y in anchors:
        accepted=x[:,ps['cost']]<=x[:,ps['energy']]
        lut=np.zeros((2,16),np.int64)
        for j,(flip,p)in enumerate(modes):
            for bits in range(16):
                if bits&(1<<p[q[6]]):lut[int(q[4]!=g0)^flip,bits]|=1<<j
        obs[q[0]].append((x,y,accepted,lut))
    # Each expression family operates on all ordered input combinations at once.
    lines=[];counts=Counter()
    for k in range(1,5):
        patterns=grammar(tuple(range(k)))
        slots=np.array(list(itertools.combinations(range(21),k)))
        for a,group in sorted(obs.items()):
            group.sort(key=lambda z:abs(z[1]),reverse=True)
            idx=np.arange(len(slots))
            for shape in patterns:
                surviving=idx
                flags=np.full(len(idx),2**48-1,np.int64)
                counts[k]+=len(idx)
                for x,target,ok,mapping in group:
                    if not len(surviving):break
                    values=lookup(shape,x,slots[surviving])
                    agreement=np.zeros(len(surviving),np.int64)
                    for j,part in enumerate((values,values[ok])):
                        if len(part):
                            hi=part.max(0);lo=part.min(0)
                            bits=(hi==target)+2*(lo==target)+4*(part.sum(0)==target)+8*(hi-lo==target)
                        else:bits=np.full(len(surviving),15 if target==-2147483648 else 0,np.int64)
                        agreement|=mapping[j,bits]
                    flags[surviving]&=agreement
                    surviving=surviving[flags[surviving]!=0]
                for j in surviving:
                    cols=slots[j].tolist()
                    lines.append((a,repr(structure(shape,cols)),int(flags[j])))
            safety()
        print(now(),k,len(patterns),counts[k],len(lines),flush=True)
    return sorted(lines),counts
def validate():
    expected,n=build()
    # Read original candidate ids only now, after recomputing without the original templates.
    from weak_candidates import instantiate
    candidates=unpack(H/'full/candidates.gz')
    actual=sorted((a,repr(structure(instantiate(i,columns))),bits)for a,i,*columns,bits in candidates)
    assert actual==expected and sum(n.values())==js(H/'full/note.json')['work'][0]
    # Verify each final answer against the original visible world exactly, no de-anonymized solver.
    training=unpack(D/'visible/training.gz')
    dev=unpack(D/'visible/development.gz')['panel']
    checks={}
    for name,items in [('all-train',[(j,w,y)for j,q,w,y,c in training]),('all',[(k,w,y)for k,chunk in sorted(dev.items())for q,w,y in chunk])]:
        out=unpack(H/'replay'/f'{name}.gz')
        assert len(out)==len(items)
        right=0
        for (j,w,y),(label,actions,record,ok) in zip(items,out):
            reading=run(actions,w)
            assert j==label and list(reading)==record and ok==int(reading.status==0 and reading.answer==y)
            right+=ok
        checks[name]=[right,len(out)]
    print(put('weak-verified.json',dict(matches=len(expected),identity=sha(raw(expected)),tuples=n,verify=checks)))
if __name__=='__main__':
    with job('weak-independent'):validate()
