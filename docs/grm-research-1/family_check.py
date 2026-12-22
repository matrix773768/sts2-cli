"""Certify source overlap by variable permutation and 0..7 exhaustive evaluation for arities 3..5."""
from numbers_io import *
from itertools import permutations
def atoms(k):
    # tests only this process; independent of all training/validation rows
    return np.random.default_rng(737100+k).integers(0,8,(k,1024),np.int32)
def foundation(k):
    return [i for i,f in enumerate(forms(k))if allocation(f,k)=='source'or(k==5 and int(sha(raw(canon(f)))[:8],16)%3==0)]
def relationships(k):
    base=foundation(k)
    all_expr=forms(k)
    x=atoms(k)
    full=np.indices((8,)*k,dtype=np.int32).reshape(k,-1)
    db=defaultdict(list);proof=[]
    for i in base+[i for i in range(len(all_expr))if i not in base]:
        g=all_expr[i]
        s=sha(exact(g,range(k),x).tobytes())
        origin=None
        for j,p in db[s]:
            if np.array_equal(exact(g,range(k),full),exact(all_expr[j],p,full)):
                origin=(j,p);break
        if origin is None:
            for order in permutations(range(k)):
                y=exact(g,order,x)
                db[sha(y.tobytes())].append((i,order))
        first=i if origin is None else origin[0]
        proof.append(dict(arity=k,template=i,train=int(i in base),canonical=first,alias_of_source=int(first in base),ordering=' '.join(map(str,origin[1]))if origin else'',checked=8**k if origin else 0,shape=str(canon(g))))
    return sorted(proof,key=lambda r:r['template'])
def strict():
    return {(int(r['arity']),int(r['template'])):(int(r['canonical']),int(r['alias_of_source'])) for r in readtab('number-equivalence')}
def main():
    rows=[];notes=[]
    for k in (3,4,5):
        rec=relationships(k)
        notes.append(dict(k=k,total=len(rec),source=sum(q['train']for q in rec),classes=len(set(q['canonical']for q in rec)),held_aliases=[q['template']for q in rec if not q['train']and q['alias_of_source']],fresh=sum(int(not q['alias_of_source'])for q in rec),independent=[q['canonical'] for q in rec if not q['alias_of_source']and q['template']==q['canonical']],trial=sha(atoms(k).tobytes())))
        rows.extend(rec);print(k,notes[-1]['held_aliases'],notes[-1]['fresh'],len(notes[-1]['independent']))
    put('families.json',dict(records=notes,table=table('number-equivalence',rows)))
if __name__=='__main__':
    with job('semantic-aliases'):main()
