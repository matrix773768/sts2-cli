"""Fixed interaction kernel. No seed, prefix, room or future action tokens."""
import os
os.environ.update(OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1")
import numpy as np
from collections import Counter
from math import sqrt


def encode(s):
    # Projected candidates and terminal resources share this schema.
    cards=s["deck"]
    traits=Counter()
    for c in cards:
        traits["card/"+c["kind"]]+=1.
        traits[f"grade/{c['kind']}/{c['level']}"]+=.58
        traits["type/"+c["card_type"]]+=.14
        for k in ("damage","block","cost","replay"):
            traits["scalar/"+k]+=.032*max(0,min(20,c[k]))
    items=Counter()
    for name,count in s["relics"]:
        items["item/"+name]+=1
        if count is not None:
            items["counter/"+name]=max(-1,min(1,count/12))
    for name in s["potions"]:
        items["potion/"+name]+=1
    x={}
    for bag,power in ((traits,.66),(items,.46)):
        size=sqrt(max(1,sum(v*v for v in bag.values())))
        x.update({k:v/size*power for k,v in bag.items()})
    x.update(bias=.27,hp=.55*s["hp"]/s["max"],max=.19*s["max"]/90,
             size=.14*len(cards)/40,belt=.12*len(s["potions"]))
    return x


def matrix(features,vocab):
    x=np.zeros((len(features),len(vocab)),np.float64)
    for i,values in enumerate(features):
        for k,v in values.items():
            if k in vocab:
                x[i,vocab[k]]=v
    return x


def interactions(similarity,is_same):
    # The quadratic term has card × card and card × relic products.
    return (.43+.57*is_same)*(.35*similarity+.65*similarity**2)


class Readout:
    def __init__(self,payload):
        self.vocab=payload["vocab"]
        self.x=np.asarray(payload["x"],dtype=np.float64)
        self.a=np.asarray(payload["weights"],dtype=np.float64)
        self.enemies=np.asarray(payload["enemy"])
        self.mean=payload["intercept"]

    def predict(self,states,enemy):
        inputs=matrix([encode(s) for s in states],self.vocab)
        kernel=interactions(inputs@self.x.T,self.enemies==enemy)
        return (self.mean+kernel@self.a).tolist()


def fit(rows):
    features=[encode(t["source"]) for t in rows]
    vocab={name:i for i,name in enumerate(sorted(set().union(*(f.keys() for f in features))))}
    x=matrix(features,vocab)
    y=np.asarray([r["z"] for r in rows])
    enemy=np.asarray([r["enemy"] for r in rows])
    counts=Counter(t["seed"] for t in rows)
    size=len(rows)/len(counts)
    # Regularize correlated outcomes more strongly for prolific ancestors.
    penalty=np.array([.23*counts[r["seed"]]/size for r in rows])
    system=interactions(x@x.T,enemy[:,None]==enemy)
    center=float(np.average(y,weights=1/penalty))
    alpha=np.linalg.solve(system+np.diag(penalty),y-center)
    assert np.isfinite(alpha).all()
    return dict(vocab=vocab,weights=alpha.tolist(),x=x.tolist(),intercept=center,enemy=enemy.tolist())
