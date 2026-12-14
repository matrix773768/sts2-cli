"""Read-only public feature and menu checks over archived inputs."""
from night import *
from series import deployment
from agent3 import initialize,stripped
from copy import deepcopy
from collections import Counter
import torch
import rl2_rollout as roll
from signals import encode
from effects import candidates
from bandit import choose,prepare
import orjson

def main():
    verify_backend()
    seen={}
    for f in sorted((JOB/"panels/pilot-mask").glob("*.receipt.json")):
        r=read(open_pin(read(f)["file"]))["worlds"][0]
        for m,d in zip(r["menus"],r["decisions"],strict=True):
            if d["reason"]=="sample" and encode(m):
                seen.setdefault((d["kind"],d["act"]),(m,r["seed"],d))
        if len(seen)==8:
            break
    assert len(seen)==8
    initialize(read(JOB/"panels/pilot-mask/plan.json")["spec"])
    for menu,seed,d in seen.values():
        roll.current_seed=seed
        assert roll.decide(menu,roll.native.POLICY,None)==(d["choice"],d)
        shadow=deepcopy(menu)
        opts=menu["decision"]["candidates"]
        shadow["decision"]["base"]=next(o["id"] for o in opts if o["id"]!=d["base"])
        a,b,_=stripped(menu)
        x,y,_=stripped(shadow)
        assert torch.equal(a,x) and torch.equal(b,y)
        assert encode(menu)==encode(shadow)
    p=deployment("train")["smith"]
    checks=Counter()
    for trial in ("policy","explore"):
        if trial=="explore":
            for rule in p["rules"].values():
                rule.update(epsilon=.20,base=.65)
        prepare(p)
        roll.native.SPEC=dict(mode="eval",model=dict(sha256=sha256(orjson.dumps(p)).hexdigest()))
        for (kind,act),(menu,seed,d) in seen.items():
            roll.current_seed=seed
            a,r=choose(menu,p,None)
            assert r["reason"]==("learned" if trial=="policy" else "sample")
            poisoned=deepcopy(menu)
            poisoned.update(seed=42,future=21)
            poisoned["public"].update(boss="never",region="never",native_counters=52)
            assert choose(poisoned,p,None)==(a,r)
            partial=deepcopy(menu)
            partial["decision"]["candidates"]=[o for o in menu["decision"]["candidates"] if o["id"]==d["base"]]
            assert choose(partial,p,None)[1]["reason"]=="fallback"
            invalid=deepcopy(menu)
            invalid["legal"][d["base"]]="invalid"
            try:
                choose(invalid,p,None)
            except AssertionError:
                checks["rejected"]+=1
            else:
                raise AssertionError("illegal action accepted")
            checks[trial]+=1
    print(checks)
    assert checks=={"policy":8,"explore":8,"rejected":16}
    return checks

if __name__=="__main__":
    main()
