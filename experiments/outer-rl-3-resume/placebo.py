"""Source-order control, only at the same eligible original skips. No learned score."""
from resume_job import *
from next_stage import rules,dev,m3
from variants import register
from credit import setup,choose
from tests import fixtures
from copy import deepcopy


def policy(include_route=False):
    out=rules(card=dict(source="first_card",skip_only=True))
    if include_route:
        out["rules"]["route"]=m3(.1)
        out["checkpoint"]=read(JOB/"models/M3.json")["checkpoint"]
    return out


def test():
    sample=fixtures()
    config=policy()
    label=register("unit-first",config)
    setup(dict(name=label,mode="eval",model=pin(JOB/f"models/{label}.json"),roots=[]))
    for k,m in sample.items():
        a,r=choose(m,config,None)
        if k=="skip":
            assert a==next(o["id"] for o in m["decision"]["candidates"] if "None" not in o["action"])
        else:
            assert a==m["decision"]["base"]
    bad=deepcopy(sample["skip"])
    bad["decision"]["candidates"][0]["projection"]=None
    assert choose(bad,config,None)[1]["reason"]=="fallback"
    print("first card checks passed",flush=True)


if __name__=="__main__":
    test()
    if "go" in sys.argv:
        with exclusive("sequence"):
            dev("first",policy())
            if "route" in sys.argv:
                dev("firstroad",policy(True))
