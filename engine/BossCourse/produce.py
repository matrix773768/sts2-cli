"""Replay selected roots and produce public-state-bound whole-fight source episodes."""
import argparse
import time
from collections import defaultdict
from common import *

def primary():
    roots={r["id"]:r for r in old("roots")}
    candidates=defaultdict(list)
    for name,model in (("R3","R3"),("combat","combat"),("latest","latest"),("repeats","latest")):
        for r in old(name):
            if r["stage"]>1 and r["pct"]==100:
                candidates[r["id"]].append((model,r))
    locked={};archive=[];tasks=[]
    for rid,items in candidates.items():
        greedy=next(r for m,r in items if m=="latest" and not r["sample"])
        if greedy["status"]!="Death" or not any(r["pass"] for m,r in items):continue
        locked[rid]=roots[rid]
        for m,r in items:
            archive.append(dict(root=rid,model=m,sample=r["sample"],rng=r["rng"],win=bool(r["pass"]),reward=r["reward"],actions_hash=r["actions_hash"]))
        sampled=[r for m,r in items if m=="latest" and r["sample"]]
        representative=next((r for r in sampled if r["pass"]),sampled[0])
        for m,r in [v for v in items if not v[1]["sample"]]+[("latest",representative)]:
            label="reference" if m=="latest" and not r["sample"] else "historical"
            tasks.append((m,label,roots[rid],fight(roots[rid],100,r["rng"],r["sample"]),r))
    assert len(locked)==52
    write(WORK/"witness-roots.json.gz",locked)
    write(WORK/"prior-attempts.json.gz",archive)
    return tasks

def compact(board,cards,ids):
    def intern(card):
        # CardFact has a canonical serde field order. Preserve dynamic cost, upgrades,
        # enchantments, replay count, afflictions and all other captured fields.
        k=json.dumps(card,separators=(",",":"))
        if k not in ids:
            ids[k]=len(cards);cards.append(card)
        return ids[k]
    for zone in ("hand","discard","exhaust","play","top","bottom"):
        board[zone]=[intern(c) for c in board[zone]]
    board["bag"]=[[intern(c),n] for c,n in board["bag"]]

def make_episode(model,label,root,j,r,native,packed=False):
    policy={k:j[k] for k in ("sample","rng","temperature","prune","pct","reward_version")}
    if "script" in j:policy["script"]=j["script"]
    if "restore_c" in j:policy["restore_step"]=j["restore_c"]["step"]
    eid=digest([root["id"],model,label,policy])
    cards=r.pop('cards') if packed else [];ids={}
    steps=r.pop("detail");boundaries=r.pop("boundaries")
    assert len(steps)==r["steps"]
    for step in steps:
        if not packed:compact(step["board"],cards,ids)
        i=step["chosen_slot"]
        assert step["action"]==step["menu"][i]==step["full_menu"][step["native"]] and step["physical"][i][2]==step["native"]
    if not packed:
        for _,c in boundaries:compact(c["board"],cards,ids)
    ep=dict(id=eid,root=root["id"],world=j["seed"],build=r["resources"]["build"],stage=root["boss"],enc=root["enc"],
            model=model,weights=INDEX["models"][model]["weights"]["sha256"],source=label,policy=policy,
            entry=r["resources"],status=r["status"],reward=r["reward"],settled=r["settled"],hash=r["actions_hash"],
            native=native,cards=cards,steps=steps,boundaries=boundaries,script_hits=r["script_hits"],
            interventions=r["interventions"])
    return ep

def store_episode(model,label,root,j,r):
    ep=make_episode(model,label,root,j,r,assets_id())
    write(WORK/"episodes"/(ep["id"]+".json.gz"),ep)
    return {k:ep[k] for k in ("id","root","world","build","stage","enc","model","source","policy","status","reward","hash","script_hits")}

from functools import lru_cache
@lru_cache(None)
def assets_id():return assets.sha(EXE)

def produce(tasks,group):
    clock=time.monotonic()
    results=[];steps=0
    for model in sorted({row[0] for row in tasks}):
        part=[r for r in tasks if r[0]==model]
        with pool(model,"witness-"+group) as w:
            for i in range(0,len(part),8):
                chunk=part[i:i+8]
                jobs=[dict(j,witness=True) for _,_,_,j,_ in chunk]
                for (_,label,root,j,ref),r in zip(chunk,run(w,jobs)):
                    assert r["valid"]
                    if ref:
                        assert (r["actions_hash"],r["status"],r["steps"])==(ref["actions_hash"],ref["status"],ref["steps"])
                    steps+=r["steps"];results.append(store_episode(model,label,root,j,r))
    out=dict(seconds=time.monotonic()-clock,steps=steps,attempts=results)
    write(WORK/("attempts-"+group+".json.gz"),out)
    print(group,len(tasks),steps,out["seconds"],flush=True)
    return results

def explore():
    roots=read(WORK/"witness-roots.json.gz")
    base=[r for r in read(WORK/"attempts-primary.json.gz")["attempts"] if r["source"]=="reference"]
    tasks=[]
    for ref in base:
        root=roots[ref["root"]]
        ep=read(WORK/"episodes"/(ref["id"]+".json.gz"))
        for i,t in enumerate((.75,2.0)):
            j=fight(root,100,root["seed"]+((21+i)<<32),True)
            j["temperature"]=t
            tasks.append(("latest",f"temperature-{t}",root,j,None))
        positions=[i for i,s in enumerate(ep["steps"]) if len(s["full_menu"])>1]
        for label,pos in (("alternative-first",positions[0]),("local-perturbation",positions[len(positions)//2])):
            step=ep["steps"][pos]
            full=[i for i in range(len(step["full_menu"])) if i!=step["native"]]
            # Enumerate the entire physically offered menu, independent of logit rank.
            native=full[int(digest([root["id"],label])[:12],16)%len(full)]
            j=fight(root,100)
            j["prune"]=False
            j["script"]=[[s["key"],s["native"]] for s in ep["steps"][:pos]]+[[step["key"],native]]
            tasks.append(("latest",label,root,j,None))
    return tasks

if __name__=="__main__":
    which=sys.argv[1]
    produce(primary() if which=="primary" else explore(),which)
