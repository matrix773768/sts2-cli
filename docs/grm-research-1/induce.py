"""Induce a vocabulary from unsegmented demonstrations. No property formula or opcode table."""
from api import *
from collections import defaultdict,Counter
def substr(seq):
    return {seq[i:j] for i in range(len(seq)) for j in range(i+1,len(seq)+1)}
def lexicon(examples):
    # All isolated occurrences must contain the same phrase. Longer explanations first.
    solo=defaultdict(set)
    for q,obs,code in examples:
        slots=[k for k in q[:3] if k>=0]
        if len(slots)==1:solo[slots[0]].add(tuple(code[:-1]))
    keys={}
    for k,sets in solo.items():
        common=set.intersection(*(substr(s) for s in sets))
        if not common:continue
        keys[k]=min(common,key=lambda p:(-len(p),p))
    return keys
ROLE=(NUM,NUM+1,NUM+2)
def compress(keys,q,c):
    sub=[(keys[k],i)for i,k in enumerate(q[:3]) if k in keys]
    sub.sort(key=lambda z:-len(z[0]))
    words=[];j=0
    while j<len(c):
        for p,i in sub:
            if tuple(c[j:j+len(p)])==p:
                words.append(ROLE[i]);j+=len(p);break
        else:words.append(c[j]);j+=1
    return tuple(words)
def expand(keys,q,control):
    words=[]
    for k in control:
        if k in ROLE:
            leaf=keys.get(q[k-NUM])
            if leaf is None:return (NUM+10,)
            words.extend(leaf)
        else:words.append(k)
    return tuple(words)
def mask_roles(q):
    return Question(*([-1]*3),*q[3:])
def shortrow(keys,ex):
    q,signal,code=ex
    return mask_roles(q),signal,compress(keys,q,code)
def check_train():
    from common import training,words
    z=training()
    keys=lexicon([a[1:] for a in z if a[0]==0])
    print('isolated',len(keys),sorted(map(len,keys.values())))
    d=defaultdict(set);c=Counter();r=Counter()
    for j,q,s,v in z:
        w=compress(keys,q,v)
        assert expand(keys,q,w)==v
        d[(q[3:],s if v[0]==LOOK else 2)].add(w)
        c[j]+=len(w);r[j]+=len(v)
    print('control patterns',len(d),'ambiguous',sum(len(v)!=1 for v in d.values()),'tokens',c,r)
if __name__=='__main__':check_train()
