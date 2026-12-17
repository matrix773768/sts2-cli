"""Zero-based cache lookups for fixed, independently reproducible paired sampling."""
from base14 import *
from collections import Counter,defaultdict
import numpy as np
def pools():
    d=dict(full=np.arange(23992),half=np.arange(11996))
    for plan in read(PLAN14)['plans']:
        for arm in ['wide','dense']:
            ids=np.asarray(plan[arm]['indices'],dtype=np.int64)
            assert len(set(ids))==len(ids)==11996 and ids.min()>=1 and ids.max()<=23992
            d[arm+str(plan['salt'])]=ids-1
    return d
def digest(arr):
    return sha256(np.asarray(arr,dtype='<i8').tobytes()).hexdigest()
def quota(x):return (x['source'],x['act'],(x['floor']-1)//4,x['enemy'])
def recreate(meta,salt):
    # Independently build queues per world. Choose the next global minimum by heap.
    import heapq
    def rank(kind,n):
        return sha256(json.dumps([kind,salt,n],separators=(',',':')).encode()).digest()
    target=Counter(map(quota,meta[:11996]))
    by=defaultdict(lambda:defaultdict(list))
    for i,row in enumerate(meta):
        by[quota(row)][row['seed']].append((rank('row',i+1),i))
    selected=defaultdict(list);counts=Counter()
    for group in sorted(target,key=lambda k:(sum(map(len,by[k].values())),rank('cell',k))):
        seq=by[group]
        def key(w):return (counts[w],rank('world',w),w)
        dense=sorted(seq,key=lambda w:rank('world',w))
        for sub in seq.values():sub.sort(reverse=True)
        take=[j for w in dense for j in reversed(seq[w])][:target[group]]
        selected['dense']+=list((group,j) for j in take)
        heap=[key(w) for w in seq]
        heapq.heapify(heap)
        for _ in range(target[group]):
            w=heapq.heappop(heap)[-1]
            selected['wide'].append((group,seq[w].pop()))
            counts[w]+=1
            if seq[w]:heapq.heappush(heap,key(w))
    return {k:[i for _,(_,i) in sorted(rows)] for k,rows in selected.items()}
