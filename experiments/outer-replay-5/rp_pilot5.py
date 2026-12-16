"""Engineering-only worlds. Validate the single-fight protocol separately from chains."""
from domain5 import *
from rp_single5 import *
from rp_chain import execute,trace_state
from rp_history5 import extract
from rp_probe import fixed
from rp_features3 import public,structure
from rp_check4 import tests
from copy import deepcopy
from rp_marks import label
from native22 import Proof
from collections import defaultdict

PILOT=(1813772708,1813446130,2041022406,1920416960,1921423620)
HOME=JOB/"pilot"


def sources():
    f=HOME/"engineering.json"
    if not f.exists():
        witness=old("witnesses/paths.json.gz",ONE)
        refs={str(v["evidence"]["seed"]):v["evidence"]["ref"] for v in witness.values()
              if v["evidence"]["seed"]==1813446130}
        refs["1813772708"]=old("neighbors/owners/H-1813772708.json.gz")["rows"][88]["file"]
        refs["2041022406"]=old("main/owners/M-2041022406.json.gz",FOUR)["rows"][345]["file"]
        for owner in old("paired/groups.json.gz",TWO):
            if owner["arm"]!="H":
                continue
            for v in owner["rows"]:
                if v["seed"] in PILOT[3:] and v.get("marks") and v["inside"]:
                    refs[str(v["seed"])]=v["file"]
                    break
        assert set(map(int,refs))==set(PILOT)
        put(f,dict(at=now().isoformat(),refs=refs,reason="two extra RP2 H first boss identities, first eligible by archive order; excluded from study"))
    return read(f)["refs"]


def eng_case(s):
    ref=sources()[str(s)]
    t=old_record(ref)
    assert t["verified"] and t["seed"]==s
    print(s,t["status"],[(f["enc"],f["entry"]) for f in t["world"]["settled"] if f["boss"]>=3],flush=True)
    return ref,t


def one(tag):
    ref=old("neighbors/owners/H-1813772708.json.gz")["rows"][88]["file"]
    t=old_record(ref)
    root=HOME/tag
    lab=Lab2(root/"lab",FIX,False,BUILD)
    try:
        for enemy in ENEMIES:
            data=measure(lab,t,enemy,0,"single-control")
            print(enemy,data["label"]["z"],data["label"]["wall"],put(root/(enemy+".json.gz"),data),flush=True)
    finally:
        lab.close()


if __name__=="__main__":
    gate(300000000)
    if sys.argv[1]=="one":
        one(sys.argv[2])
    if sys.argv[1]=="pick":
        for seed in PILOT:
            eng_case(seed)
