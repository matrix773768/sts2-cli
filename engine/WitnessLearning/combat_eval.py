"""Paired natural fights, complete NoSL runs and historical probes. Evaluation-only outputs."""
import re
import time
from collections import Counter
from native_jobs import *
def score_fight(row,root):
    assert row["valid"] and row["status"] in ("Death","BattleVictory")
    win=row["status"]=="BattleVictory";hp=row["final_hp"] if win else 0
    return dict(id=root["id"],seed=root["seed"],enc=root["enc"],act=root["act"],boss=root["boss"],room=root["room"],
                win=int(win),hp=hp,entry=row["entry_hp"],loss=row["entry_hp"]-hp,potions=row["potions_used"],
                steps=row["steps"],actions=row["actions_hash"])

def card(step,slot):
    move=step["menu"][slot];m=re.search(r"hand_idx: (\d+)",move);target=re.search(r"target: Some\((\d+)\)",move)
    if not m:return move
    name=step["board"]["hand"][int(m[1])]["kind"]
    return name+("@"+target[1] if target else "")

def probes(w):
    roots=history()
    forced=gz(REPO/"experiments/m1-rep-6/mechanisms.json.gz")
    cases=[dict(fulljob(r["seed"]),task="C",detail=True,**{k:v for k,v in r.items() if k!="seed"}) for r in roots]
    for label,index in (("raiders-turn3",0),("five-card",-1)):
        j=next(r for r in cases if r["id"]==label)
        cases.append(dict(j,id=label+"-forced",force=forced[index]["forced"]))
    rows=run(w,cases);out={}
    for j,r in zip(cases,rows,strict=True):
        steps=r["detail"];first=steps[0]
        tail=next((s for s in steps if s["board"]["turn"]!=first["board"]["turn"]),None)
        first_turn=[s for s in steps if s["board"]["turn"]==first["board"]["turn"]]
        ranks=lambda s:[1+sum(x>z for x in s["logits"]) for z in s["logits"]]
        slam=[(card(first,i),ranks(first)[i],first["logits"][i]) for i in range(len(first["logits"])) if card(first,i).startswith("BodySlam")]
        out[j["id"]]=dict(status=r["status"],hp=r["final_hp"] if r["status"]=="BattleVictory" else 0,
                first_action=card(first,first["chosen"]),first_turn=[card(s,s["chosen"]) for s in first_turn],
                block=first["board"]["block"],slam=slam,initial_enemies=[e["hp"] for e in first["board"]["enemies"]],
                next_enemies=[e["hp"] for e in tail["board"]["enemies"]] if tail else None,
                forced_ranks=[ranks(s)[s["chosen"]] for s in steps[:6]],hash=r["actions_hash"])
    return out

def evaluate(tag,replicate=False):
    ts=time.perf_counter()
    folder=None if tag=="A" else assets.verify(js(MODELS/"best.json")["files"]["weights"]).parent
    prefix="replication-" if replicate else ""
    lock=js(RUN/(prefix+"eval-lock.json"))
    if replicate:assert lock["replication_B"]==js(MODELS/"best.json")["files"]["weights"]["sha256"]
    roots=gz(RUN/(prefix+"natural-panel.json.gz"));natural=[];full=[]
    with workers(folder) as w:
        for off in range(0,len(roots),32):
            part=roots[off:off+32]
            natural.extend(score_fight(row,r) for row,r in zip(run(w,[fight(r,0) for r in part]),part,strict=True))
        for off in range(0,len(lock["full"]),32):
            seeds=lock["full"][off:off+32]
            for row in run(w,[fulljob(s) for s in seeds]):
                full.append({k:row[k] for k in ("seed","floor","act","boss","pass","status","steps","actions_hash")})
        probe=probes(w) if not replicate else None
    zipout(RUN/(prefix+tag+"-natural.json.gz"),natural)
    zipout(RUN/(prefix+tag+"-full.json.gz"),full)
    if probe is not None:save(RUN/(tag+"-probes.json"),probe)
    print(tag,len(natural),len(full),time.perf_counter()-ts,flush=True)

if __name__=="__main__":evaluate(sys.argv[1],"--replicate" in sys.argv)
