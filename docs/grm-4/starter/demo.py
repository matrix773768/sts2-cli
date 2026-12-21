"""Synthetic interface smoke test only. The shared MLP trains on isolated entities.
No game labels, pair examples, role-dependent shortcuts, or identity inputs.
"""
import numpy as np
from itertools import product
from micro import Entity, Event, State, rollout, reach

topics=('alpha','beta','guard','hit')
effects=('beta','guard','hit')
def features(a,e):
    watch,produce,n=a.syntax
    return np.array([float(x==watch) for x in topics]+[float(x==e.tag) for x in topics]+
                    [float(x==produce) for x in effects]+[a.owner==e.owner,a.active],dtype=float)

def train(seed):
    rows=[]
    for w,o,tag,owner,active in product(topics,effects,topics,(0,1),(False,True)):
        a=Entity(0,'anonymous',(w,o,1),owner,active)
        y=1+effects.index(o) if active and owner==0 and w==tag else 0
        rows.append((features(a,Event(tag)),y))
    x=np.stack([r[0] for r in rows])
    y=np.eye(4)[[r[1] for r in rows]]
    rng=np.random.default_rng(seed)
    w=rng.normal(0,.35,(x.shape[1],48))
    b=np.zeros(48)
    v=rng.normal(0,.35,(48,4))
    d=np.zeros(4)
    def predict(x):
        h=np.tanh(x@w+b)
        z=h@v+d
        p=np.exp(z-z.max(axis=1,keepdims=True))
        return h,p/p.sum(axis=1,keepdims=True)
    weights=(1+10*(1-y[:,0:1]))
    for step in range(1600):
        h,p=predict(x)
        dz=(p-y)*weights/weights.sum()
        dh=(dz@v.T)*(1-h*h)
        v-=.35*(h.T@dz)
        d-=.35*dz.sum(axis=0)
        w-=.35*(x.T@dh)
        b-=.35*dh.sum(axis=0)
    for a in (v,d,w,b): a.flags.writeable=False
    def respond(a,e,s):
        p=predict(features(a,e)[None,:])[1][0]
        k=int(p.argmax())  # deterministic decode in smoke test only
        return [(1.,() if k==0 else (Event(effects[k-1],a.syntax[2],a.owner),))]
    return respond,int((predict(x)[1].argmax(axis=1)==y.argmax(axis=1)).sum()),len(rows)

if __name__=='__main__':
    for seed in (11,19,43):
        reply,right,n=train(seed)
        actors=[Entity(1,'card',('alpha','beta',1)),Entity(2,'power',('beta','guard',8)),
                Entity(3,'relic',('guard','hit',5)),Entity(4,'enemy',('guard','hit',40),1)]
        paths=rollout(State(),actors,[(.6,(Event('alpha'),)),(.4,())],reply)
        print(seed,'train',right,n,'P(block>=8)',reach(paths,8),
              'paths',[(b.p,b.state.block,b.state.hp) for b in paths])
        if sorted((b.p,b.state.block,b.state.hp) for b in paths)!=[(.4,0,40),(.6,8,35)]:
            raise RuntimeError('unexpected smoke result')
