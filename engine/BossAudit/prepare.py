"""Reconcile the night bank and real exposures before inspecting combat outcomes."""
from collections import Counter
import gzip
import json
from build import REPO, assets
import sys
sys.path.insert(0,str(REPO/"engine/NightResults"))
from confirm import NIGHT, RESULT, groups_for, read_checkpoint, read, base

WORK=assets.resolve("experiment-logs/rep9a")
def save(name,data):
    with gzip.open(WORK/name,"wt",encoding="utf8") as f:
        json.dump(data,f,separators=(",",":"))
def load(name):
    with gzip.open(WORK/name,"rt",encoding="utf8") as f:return json.load(f)

def main():
    WORK.mkdir(exist_ok=True)
    start=read_checkpoint(NIGHT/"start.pt")["state"]
    end=read_checkpoint(NIGHT/"latest.pt")["state"]
    groups=groups_for(end,final_bank=True)
    rows=[]
    for stage,encs in groups.items():
        if "boss" not in stage:continue
        for roots in encs.values():
            for r in roots:
                exp=end["exposures"].get(r["id"],0)-start["exposures"].get(r["id"],0)
                rows.append(dict(r,exposure=exp))
    reports=sorted(NIGHT.glob("update-*.json"))
    total=Counter()
    for i,p in enumerate(reports,37):
        r=read(p)
        assert r["update"]==i
        total.update(r["strata"])
    assert i==8213
    for stage in range(1,5):
        part=[r for r in rows if r["boss"]==stage]
        assert sum(r["exposure"] for r in part)==total[f"{min(stage,3)}/boss{stage}"]
    history={}
    for p in [NIGHT/"start.pt",*NIGHT.glob("milestone-*.pt"),NIGHT/"latest.pt"]:
        cp=read_checkpoint(p)
        history[cp["ppo_steps"]]=cp["state"]["success"]
    save("history.json.gz",history)
    save("roots.json.gz",rows)
    print(len(rows),base.EXP.parent,flush=True)
if __name__=="__main__":
    main()
