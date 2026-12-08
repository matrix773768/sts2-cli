"""Query/label joining has explicit train, development, and sealed confirmation roles."""
from collections import defaultdict

import numpy as np
import torch

from bv_paths import ARM, OUT, open_pin, read, sha
from bv_features import Codec, fingerprint

ROOMS=("ordinary","elite","boss")
PHASES=("early","middle","late")
OPEN=("train","dev")
SEALED=("confirm","marginal")


def phase(floor):
    return "early" if floor<=5 else "middle" if floor<=10 else "late"


def source_events(row):
    x=row["public"]
    return dict(floor=x["floor"],stage=phase(x["floor"]),initial=x["floor"]==0,
                hp_ratio=x["hp"]/x["max"],description=dict(cards=len(x["deck"]),upgrades=sum(c["level"]>0 for c in x["deck"]),
                 relics=len(x["relics"]),potions=len(x["potions"]),
                 dmg=sum(max(0,c["damage"]) for c in x["deck"]),block=sum(max(0,c["block"]) for c in x["deck"]),
                 cost=sum(c["cost"] for c in x["deck"]),gold=x["gold"],max_hp=x["max"]))


class Dataset:
    def __init__(self,roles,device="cpu",*,after_seal=False):
        assert set(roles)<=set(OPEN+SEALED)
        if set(roles)&set(SEALED):
            if not after_seal:
                raise ValueError("Independent labels stay sealed until model selection")
            seal=read(OUT/"model-sealed.json")
            open_pin(seal["weights"])
            contract=OUT/"training-freeze.json"
            assert sha(contract)==seal["freeze"] and read(contract)["panels"]==seal["panels"]
            for role in SEALED:
                locked=OUT/f"plan-{role}.json.gz"
                assert sha(locked)==seal["panels"][role]
        self.roles=tuple(roles)
        self.codec=Codec()
        self.meta=[]
        self.labels=[]
        self.receipts={}
        self.missing=defaultdict(int)
        self.coverage={}
        for role in roles:
            prev=self.codec.coverage.copy()
            self.add_panel(role)
            self.coverage[role]=[
                dict(group=k[0],name=k[1],status=k[2],description=k[3],truncated=k[4],occurrences=v)
                for k,v in sorted((self.codec.coverage-prev).items())]
        self.batch=self.codec.arrays(device)
        self.device=device
        self.b=torch.from_numpy(np.array([r["build_id"] for r in self.meta],np.int64)).to(device)
        self.h=torch.tensor([r["h"] for r in self.meta],dtype=torch.float32,device=device)
        self.labels_by_panel={role:np.array([i for i,x in enumerate(self.labels) if x[1]==role],np.int64) for role in roles}
        data=np.asarray([(q,z,y) for _,_,q,z,y in self.labels],np.float32)
        self.q=torch.from_numpy(data[:,0].astype(np.int64)).to(device)
        self.z=torch.from_numpy(data[:,1]).to(device)
        self.y=torch.from_numpy(data[:,2]).to(device)

    def add_panel(self,role):
        manifest=OUT/f"plan-{role}.json.gz"
        ledger=OUT/f"labels-{role}-main.json.gz"
        planned=read(manifest)["rows"]
        results=read(ledger)
        assert results["summary"]["received"]==len(results["receipts"])
        self.receipts[role]=dict(plan=sha(manifest),result=sha(ledger),assigned=len(planned),
                                  completed=results["summary"]["received"],arm=ARM)
        by={r.get("identity"):r for r in results["receipts"] if r.get("identity") is not None}
        for group in planned:
            company=by.get(group["identity"])
            if company is None:
                self.missing[role]+=sum(len(q["keys"]) for b in group["views"] for q in b["queries"])
                continue
            assert company["seed"]==group["seed"]
            recs={(r["view"],r["enc"],r["mode"],r["i"]):r for r in company["results"]}
            assert len(recs)==len(company["results"])
            for i,view in enumerate(group["views"]):
                source=view["public"]
                b=self.codec.add_build(source)
                for q in view["queries"]:
                    h=source["hp"] if q["mode"]=="actual" else source["max"]
                    assert q["mode"]!="actual" or h<source["max"]
                    enc=str(q["enc"])
                    idx=self.codec.add_query(source,enc,q["mode"],h,q["room"])
                    assert idx==len(self.meta)
                    self.meta.append(dict(role=role,group=group["group"],seed=group["seed"],view=i,
                         build_id=b,kind=group["kind"],mode=q["mode"],enc=enc,room=q["room"],h=h,
                         fingerprint=fingerprint(source),max=source["max"],recipe=view.get("name"),
                         native_key_count=len(q["keys"]),**source_events(view)))
                    for j,key in enumerate(q["keys"]):
                        label=recs.get((i,enc,q["mode"],j))
                        if label is None or not label["verified"]:
                            self.missing[role]+=1
                            assert label is None or "z" not in label
                        else:
                            assert label["key"]==key and label["h"]==h
                            z,y=label["z"],label["y"]
                            assert (z==1 and y==0) or (z==0 and y>0)
                            self.labels.append((j,role,idx,z,y))

    def mini(self,ids):
        ids=torch.as_tensor(ids,dtype=torch.long,device=self.device)
        q=self.q[ids]
        return self.batch.builds(self.b[q]),self.batch.queries(q),self.z[ids],self.h[q],self.y[ids]

    @torch.inference_mode()
    def predict(self,net,role,chunk=256):
        q=[i for i,x in enumerate(self.meta) if x["role"]==role]
        out=[]
        for start in range(0,len(q),chunk):
            idx=torch.as_tensor(q[start:start+chunk],device=self.device)
            out.append(net(self.batch.builds(self.b[idx]),self.batch.queries(idx)).cpu().numpy())
        return dict(zip(q,np.concatenate(out),strict=True))


class SourceSampler:
    PROPORTIONS=(.35,.35,.30)

    def __init__(self,dataset,seed):
        self.gen=np.random.default_rng(seed)
        lookup=defaultdict(lambda:defaultdict(list))
        for row in dataset.labels_by_panel["train"]:
            _,_,qid,_,_=dataset.labels[row]
            q=dataset.meta[qid]
            lookup[(q["stage"],q["room"])][q["seed"]].append(row)
        self.lanes=[(key,list(lookup[key].values())) for key in
                    ((stage,room) for stage in PHASES for room in ROOMS)]
        weights=np.repeat(self.PROPORTIONS,3)
        self.weight=weights/3

    def take(self,n):
        result=[]
        for i,population in enumerate(self.gen.multinomial(n,self.weight)):
            group=self.lanes[i][1]
            assert group
            ids=self.gen.integers(len(group),size=population)
            draws=self.gen.random(population)
            result.extend(group[k][int(v*len(group[k]))] for k,v in zip(ids,draws,strict=True))
        return self.gen.permutation(result)

    def state(self):
        return self.gen.bit_generator.state
