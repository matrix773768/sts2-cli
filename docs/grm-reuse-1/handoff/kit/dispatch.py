"""Reference queue dispatcher. Use a separate process for private evaluation."""
from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class State:
    step: int               # number of programs already tested
    available: tuple        # queues 0, 1, 2
    counts: tuple
    # Previous observations, not the held-out verification rows.
    # Each entry: queue, fraction equal, mean scaled absolute error, fraction above.
    history: tuple
    static: tuple           # predeclared, public descriptors only

@dataclass(frozen=True)
class Trace:
    probes: tuple           # (queue, candidate, feedback, matches_all)
    selected: Optional[int]
    def at(self, budget):
        if not 0<=budget<=len(self.probes) and self.selected is None:
            raise ValueError('missing prefix')
        if budget<0:raise ValueError('budget')
        return self.selected if len(self.probes)<=budget else None

def summarize(pred, y):
    if len(pred)!=len(y) or not y:raise ValueError('observation count')
    n=len(y)
    return (sum(p==t for p,t in zip(pred,y))/n,
            sum(abs(p-t)/(1+abs(p)+abs(t)) for p,t in zip(pred,y))/n,
            sum(p>t for p,t in zip(pred,y))/n)

def run(queues,y,probe,policy,limit=512,feedback=True,static=()):
    # Each queue is already ranked. Neither policy nor probe receives private labels.
    if limit<0 or len(queues)!=3:raise ValueError('setup')
    q=tuple(tuple(int(x) for x in a) for a in queues)
    if len(set(x for a in q for x in a))!=sum(map(len,q)):raise ValueError('duplicate candidate')
    y=tuple(int(t) for t in y)
    counts=[0]*3
    obs=[];trace=[]
    for step in range(limit):
        available=tuple(counts[i]<len(q[i]) for i in range(3))
        if not any(available):break
        state=State(step,available,tuple(counts),tuple(obs),tuple(static))
        j=policy(state)
        if j not in (0,1,2) or not available[j]:raise ValueError('unavailable queue')
        ix=q[j][counts[j]];counts[j]+=1
        pred=tuple(int(p) for p in probe(ix))
        vals=summarize(pred,y)
        ok=pred==y
        trace.append((j,ix,vals,ok))
        if ok:return Trace(tuple(trace),ix)
        obs.append((j,)+ (vals if feedback else (None,None,None)))
    return Trace(tuple(trace),None)

def hard(s):return max(j for j in range(3) if s.available[j])
def rotate(s):
    # If a queue is empty, skip its turn exactly as zip_longest in the pilot.
    return min((j for j in range(3) if s.available[j]), key=lambda j:(s.counts[j],-j))
