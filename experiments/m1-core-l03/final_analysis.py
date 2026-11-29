from collections import Counter
import gzip
import json
import numpy as np
from analyze import E, avg, paired, rows, runstats, search

out=E/"final"
def load(name):return rows("final/"+name)
def combat(rs):
    notes=[n for r in rs for n in r["notes"]]
    return dict(n=len(rs),status=Counter(r["status"] for r in rs),loss=avg([r["root"]["hp"]-r["end"] for r in rs]),
                supported=sum("Ok" in r["support"] for r in rs),searched=sum(any("mode" in n for n in r["notes"]) for r in rs),
                changed=sum(any(n["i"]!=n["ref"] for n in r["notes"]) for r in rs),
                room_types=Counter(r["root"]["room"] for r in rs),rounds=search(notes),wall=sum(r["combat_s"] for r in rs))
def main():
    data={}
    for phase in ("dev","confirm"):
        v=load(f"{phase}-v2.jsonl.gz")
        g=load("confirm-g2.jsonl.gz") if phase=="confirm" else rows("dev-g2.jsonl.gz")
        assert len(g)==len(v)==(32 if phase=="dev" else 64)
        unchanged=0;bound=0
        for a,b in zip(g,v):
            assert a["seed"]==b["seed"] and a["battles"][0]["board_sha"]==b["battles"][0]["board_sha"]
            for n in b["notes"]:
                assert b["actions"][n["step"]]==n["i"]
                if "samples" in n:
                    j=n["winner"];vs=n["samples"]
                    assert n["options"][j][0]==n["i"]
                    assert all(len(x)==(1 if n["mode"]=="exact" else 8) for x in vs.values())
                    if j:
                        assert None not in vs["0"]+vs[str(j)]
                        if n["mode"]=="mc":
                            rev=n["reevaluation"];assert None not in rev["0"]+rev[str(j)]
                    bound+=1
            if not any(n["i"]!=n["ref"] for n in b["notes"]):
                assert a["actions"]==b["actions"] and a["status"]==b["status"]
                unchanged+=1
        def diff(fn):return paired([fn(b)-fn(a) for a,b in zip(g,v)])
        data[phase]=dict(g2=runstats(g),v2=runstats(v),unchanged_identical=unchanged,verified_bindings=bound,
            paired_floor=diff(lambda r:r["final"]["floor"]),paired_act2=diff(lambda r:int(r["final"]["act"]>=2)),
            paired_clear=diff(lambda r:int(r["status"]=="Victory")),
            paired_boss1=diff(lambda r:int(any(b["room"]=="Boss" and b["act"]==1 and b["status"]=="Victory" for b in r["battles"]))))
    v=load("natural-k8.gz");g=rows("natural-g2.gz");k32=load("natural-k32.gz")
    assert len(v)==len(g)==64 and len(k32)==16
    assert all(a["root"]["board_sha"]==b["root"]["board_sha"] for a,b in zip(v,g))
    data["natural"]={arm:combat(rs) for arm,rs in [("g2",g),("guide",rows("natural-guide.gz")),("l0",rows("natural-l0.gz")),("v2",v),
                      ("k8_first16",v[:16]),("k32_first16",k32)]}
    data["natural_paired_hp"]=paired(np.array([b["end"]-a["end"] for a,b in zip(g,v)]).reshape(32,2).mean(axis=1))
    data["synthetic"]={}
    for panel in ("6a","6b2"):
        tab={};arms={}
        for arm in ("g2","v2","guide","l0"):
            p=(out if arm=="v2" else E)/f"panel-{panel}-{arm}.gz"
            arms[arm]=rs=json.load(gzip.open(p))
            tab[arm]=dict(n=len(rs),status=Counter(r["status"] for r in rs),mean_hp=avg([r["end"] for r in rs if r["terminal"]]),
                          searched=sum(any("mode" in n for n in r["notes"]) for r in rs),
                          intervened=sum(any(n["i"]!=n["ref"] for n in r["notes"]) for r in rs))
        assert [(r["family"],r["seed"]) for r in arms["v2"]]==[(r["family"],r["seed"]) for r in arms["g2"]]
        data["synthetic"][panel]=tab
    (out/"analysis.json").write_text(json.dumps(data,indent=1,allow_nan=False))
if __name__=="__main__":main()

