"""Support uses fitted nonterminal observations, without evaluation labels."""
from samples5 import *
from itertools import combinations
from functools import lru_cache
NAMES='draw choice fallen multiHit strength rage demon feelNoPain temporary bomb thorns rupture vulnerableFoe weakFoe minion artifactFoe strongFoe top multiCard exhaustCard selfCostCard bombCard headbutt trance inflame anger pommel rageCard demonCard slam potion revive'.split()
@lru_cache(None)
def bits(k):return tuple(i for i in range(32) if k>>i&1)
def codes(k,d):return [sum(1<<i for i in z)for z in combinations(bits(k),d)]
def key(k):return '+'.join(NAMES[i] for i in bits(k))
def signatures(l,x,y):
    # Sorted sum per actual embedding bucket, in float64, on nonempty rows.
    assert np.isfinite(y).all()
    b=np.repeat(np.arange(len(l),dtype='int64'),l)*65536+(x&65535)
    a=b.argsort(kind='stable');v=b[a]
    i=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1]
    w=np.add.reduceat(y[a].astype('d'),i);v=v[i][w!=0];w=w[w!=0]
    arr=np.rec.fromarrays([(v&65535).astype('<u2'),w.astype('<d')])
    cut=np.bincount(v>>16,minlength=len(l)).cumsum()*arr.itemsize
    data=memoryview(arr.tobytes());out=[];s=0
    for end in cut:
        out.append(sha(data[s:end])[:32] if end>s else '');s=end
    return out
def support():
    guard()
    hist=Counter();sig=set();types=set();counts=defaultdict(Counter);worlds=defaultdict(set)
    for name in ['maths','nat2']:
        for p in get(f'data/{name}/parts.json')['parts']:
            m,(l,x,y,k)=chunk(p)
            types.update(map(int,np.unique(x)))
            sig.update(signatures(l,x,y))
            j=0
            for act,w,_,_,room,size,z in m:
                worlds[act].add(w);d=counts[act];d['root']+=1;d[room]+=1
                for a in z:
                    h,hole,desc=map(int,k[j])
                    if l[j]:
                        hist[h]+=1;d['trained']+=1;d['gap']+=hole;d['handled']+=desc;d['tokens']+=int(l[j])
                    else:d['terminal']+=1
                    j+=1
    sig.discard('')
    s=Counter()
    for h,n in hist.items():
        for i in (1,2,3):
            for z in codes(h,i):s[z]+=n
    keys=Counter(x&65535 for x in types)
    v=dict(train=counts,worlds={i:len(w) for i,w in worlds.items()},signatures=len(sig),terms=len(types),
        buckets=len(keys),mixed=sum(x>1 for x in keys.values()),flags=NAMES,support=dict(sorted(s.items())))
    save('fit-signatures.gz',sorted(sig));save('support.json',v)
    print(v['train'],v['signatures'],len(s))
def novelty():
    seen=set(map(int,get('support.json')['support']))
    @lru_cache(None)
    def check(k):
        pairs=[z for z in codes(k,2)if z not in seen and set(codes(z,1))<=seen]
        triples=[z for z in codes(k,3)if z not in seen and set(codes(z,2))<=seen]
        return [pairs,triples]
    return check
if __name__=='__main__':support()
