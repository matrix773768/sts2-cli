"""Positive and negative checks on pilot worlds and matched-camp fallbacks."""
from copy import deepcopy
from math import isclose
from rl2_env import JOB,ONE,open_pin,read,save
import rl2_rollout as policy
from rl2_reward import price,parts,matches
from choice import decide
import torch


def main():
    saved=read(JOB/"models/matched-camp.json")
    assert saved==read(open_pin(read(ONE/"models.json")["matched-camp"]["file"]))
    assert saved["upgrade_at"]=={"1":.76,"2":.75}
    seen={}
    for path in (JOB/"panels/pilot-speed").glob("*.json.gz"):
        r=read(path)["worlds"][0]
        for req,d in zip(r["menus"],r["decisions"],strict=True):
            assert req["step"]==d["step"]
            if d["reason"]=="sample":
                seen.setdefault((d["act"],d["kind"]),(r["seed"],req,d))
        if len(seen)==8:
            break
    assert len(seen)==8
    policy.initialize(dict(mode="sample",model=__import__("rl2_env").pin(JOB/"models/A0.json")))
    for key,(seed,req,d) in seen.items():
        policy.current_seed=seed
        action,receipt=policy.decide(req,policy.native.POLICY,None)
        assert receipt==d and action==d["choice"]
        n=len(d["probs"])
        b=[o["id"] for o in req["decision"]["candidates"]].index(d["base"])
        for alpha in (.3,.8):
            matches(policy.prior(n,b,alpha).tolist(),[float(torch.tensor((1-alpha)/n)+
                (alpha if i==b else 0.)) for i in range(n)])
        poison=deepcopy(req)
        poison.update(future=42,seed=3)
        poison["public"].update(native_counters=False,boss="secret",region="secret")
        assert policy.decide(poison,policy.native.POLICY,None)[1]==d
        invalid=deepcopy(req)
        invalid["legal"][d["base"]]="bad"
        try:
            policy.decide(invalid,policy.native.POLICY,None)
        except AssertionError:
            pass
        else:
            raise AssertionError("bad binding accepted")
    evidence=[]
    for act,threshold in [(1,76),(2,75)]:
        _,req,_=seen[act,"rest"]
        req=deepcopy(req)
        req["public"]["max"]=100
        opts=req["decision"]["candidates"]
        assert len(opts)==2
        for hp in (threshold-1,threshold,100):
            req["public"]["hp"]=hp
            for o in opts:
                o["projection"]["hp"]=hp+int(o==opts[0])
            a,d=decide(req,saved,None)
            expect=opts[int(hp>=threshold)]["id"] if hp<100 else d["base"]
            assert a==expect
            evidence.append([act,hp,a,expect])
        opts[0]["projection"]=None
        assert decide(req,saved,None)[1]["reason"]=="fallback"
    assert isclose(price(parts(2,2,8,9,2))[3],.28)
    assert isclose(price(parts(2,2,8,9,2))[1],4.07)
    save(JOB/"witness.json",dict(matched=evidence,menus=[list(k) for k in seen],negative=len(seen)))


if __name__=="__main__":
    main()
