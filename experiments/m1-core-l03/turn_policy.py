"""Common-world first action + public G2 continuation, replanned once per turn."""
import hashlib
import json
import random
from collections import Counter
from time import perf_counter

import numpy as np
from value_rust import FrozenValue, move, payoff, project_c, torch
from actors import Actors, project

class Planner(Actors):
    def __init__(self, ids, k=4):
        super().__init__(ids)
        self.value=FrozenValue()
        self.k=k

    def choose_search(self,p,rpc):
        b=p["board"]
        if p["opening"]:
            self.mem=self.old.g2.encoder.initial_history()
            self.hist=[[] for _ in b["enemies"]]
            self.last_turn=0
            self.planned=0
        before=self.mem.copy()
        ref,category,_=self.choose("g2",p)
        note=dict(category=category,ref=ref)
        if "Err" in p["support"]:
            return ref,note|dict(reason="belief/"+p["support"]["Err"])
        if b["round"]!=self.last_turn:
            self.last_turn=b["round"]
            for i,e in enumerate(b["enemies"]):
                if e["hp"]>0:self.hist[i].append(move(e,i,len(b["enemies"]),b["round"]))
        if self.planned==b["turn"] or category not in ("model","model_subset"):
            return ref,note|dict(reason="continuation/"+category)
        h,keys,reason=project(p,self.ids,Counter())
        if reason or len(keys)<2:return ref,note|dict(reason="single or unsupported")
        self.planned=b["turn"]
        start=perf_counter()
        # First instance of each public equivalent effect/target, plus the actual G2 reference.
        choices=[ref]
        def identity(i):
            a=p["bindings"][i]
            return [a[0],b["hand"][a[1]],a[2]] if a[0]=="play" else a
        for i in keys:
            if all(identity(i)!=identity(j) for j in choices):choices.append(i)
        exact=p["support"]["Ok"]
        rng=random.Random(hashlib.sha256(json.dumps(b,sort_keys=True).encode()).digest())
        note.update(mode="exact" if exact else "mc",options=choices)
        def evaluate(options,k):
            vals={i:[] for i in options}
            leaves=[]; tags=[]
            for _ in range(k):
                root=rpc(dict(seed=rng.getrandbits(63)))
                if root["board"]!=b or [a for a in p["bindings"] if a[0]!="other"]!=root["bindings"]:
                    raise ValueError("root menu")
                for first in options:
                    n=root
                    mem=self.old.advance(before,h,h["actions"][keys.index(first)])
                    action=p["bindings"][first]
                    for depth in range(16):
                        n=rpc(dict(parent=n["node"],action=action))
                        bb=n["board"]
                        if bb["terminal"] is not None:
                            val=float(payoff(torch.tensor(self.opening["hp"]-bb["hp"]),torch.tensor(self.opening["max_hp"]))) if bb["terminal"] else -50.
                            vals[first].append(val)
                            break
                        if n["boundary"] is not None:
                            tags.append((first,len(vals[first])))
                            vals[first].append(None)
                            leaves.append(project_c(bb,n["boundary"],p["state"],self.ids,self.hist))
                            break
                        f=n|dict(state=p["state"])
                        hh,kk,why=project(f,self.ids,Counter())
                        if why or not kk or n["bindings"][n["suggested"]][0]=="drink":
                            vals[first].append(None)
                            break
                        j=self.old.rank(hh,mem,self.opening)[0]
                        mem=self.old.advance(mem,hh,hh["actions"][j])
                        action=n["bindings"][kk[j]]
                    else:vals[first].append(None)
            if leaves:
                vs=self.value.forward(leaves,self.opening)[-1].tolist()
                for (i,j),v in zip(tags,vs):vals[i][j]=v
            return vals
        try:
            vals=evaluate(choices,1 if exact else self.k)
            note["samples"]=vals
            complete={i:float(np.mean(v)) for i,v in vals.items() if None not in v and np.isfinite(v).all()}
            selected=ref
            if ref not in complete:note["reason"]="incomplete reference"
            else:
                winner=max(complete,key=complete.get)
                if complete[winner]-complete[ref]>1e-5:
                    if exact:selected=winner
                    else:
                        check=evaluate([ref,winner],self.k)
                        note["reevaluation"]=check
                        if all(None not in v for v in check.values()):
                            ds=np.subtract(check[winner],check[ref])
                            note["paired_se"]=float(np.std(ds,ddof=1)/np.sqrt(len(ds)))
                            if ds.mean()>max(1e-5,note["paired_se"]):selected=winner
                        if selected==ref:note["reason"]="uncertain reevaluation"
                note.setdefault("reason","evaluated")
            if selected!=ref:self.mem=self.old.advance(before,h,h["actions"][keys.index(selected)])
        except ValueError as e:
            selected=ref
            note["reason"]="rejected/"+str(e)
        return selected,note|dict(wall=perf_counter()-start)

