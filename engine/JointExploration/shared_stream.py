"""Supplementary within-root intervention: all nine goals reuse a single policy stream."""
from collections import Counter,defaultdict
from contextlib import ExitStack
from joint import *
from candidates import seed_for
from goals2 import grid,scale,draw_count
from execute2 import condensed

def lock():
    ss=gz(OUT/"confirm.json.gz");chosen=[]
    for kind,n in (("B",16),("C",48)):
        group=sorted((s for s in ss if s["kind"]==kind),key=lambda s:stable("same-stream-audit",s["world"]))
        chosen.extend(s["world"] for s in group[:n])
    save(RESULT/"stream-lock.json",dict(worlds=chosen,arms="DFG",replicates=9,
        protocol="Fix the 9D.1 repeat-zero actor seed and native world across all nine targets within each of 64 roots; G must be invariant.",
        chosen_by="Hash and start type only; auxiliary diagnostic outside main budgets",locked=time.time()))

def run_study():
    ss={s["world"]:s for s in gz(OUT/"confirm.json.gz")};ids=js(RESULT/"stream-lock.json")["worlds"]
    rule=js(RESULT/"grid-lock.json")["rule"];records=[];clock=time.monotonic()
    originals={}
    for f in sorted((OUT/"confirm").glob("*.gz")):
        for g in gz(f)["groups"]:
            if g["world"] in ids:
                for r in g["attempts"]:
                    if r["arm"] in "DFG" and r["rep"]==0:originals[g["world"],r["arm"]]=r
    assert len(originals)==3*len(ids)
    for tag in "DFG":
        with workers(exe=EXE,scratch=OUT) as w:
            for d in w.dirs:shutil.copyfile(assets.verify(NEUTRAL if tag=="G" else HEAD),d/"demand.json")
            for off in range(0,len(ids),8):
                req=[];keys=[]
                for world in ids[off:off+8]:
                    s=ss[world];goals=grid(scale(s["public"],draw_count(s)),rule) if tag=="F" else GRID
                    for rep,target in enumerate(goals):
                        req.append(dict(task(s,tag,rep),goal=target,use_head=True,neutral=tag=="G",survey_sample=True,rng=seed_for(s,0)))
                        keys.append((world,rep))
                for (world,rep),j,row in zip(keys,req,run(w,req),strict=True):
                    s=ss[world];pool=Pool();r=extract(row,s,j,tag,rep,pool)
                    r["growth"]=fingerprint([pool.boards[r["end"]]["powers"],pool.boards[r["end"]]["max_hp"],r["effects"]["inventory"]])
                    v=condensed(r,j,True)
                    if rep==0:assert fingerprint(v)==fingerprint(originals[world,tag])
                    records.append(dict(world=world,**v))
    zipout(OUT/"shared-stream.json.gz",records)
    stats={}
    for tag in "DFG":
        z=Counter()
        for world in ids:
            rr=sorted([r for r in records if r["world"]==world and r["arm"]==tag],key=lambda r:r["rep"])
            assert len({r["rng"] for r in rr})==1 and len(rr)==9
            routes=len({r["route"] for r in rr});effects=len({(r["damage"],r["loss"]) for r in rr})
            if tag=="G":assert routes==effects==1
            z.update(dict(routes=routes,effects=effects,changed_routes=routes>1,changed_effects=effects>1))
            for i in (0,3,6):
                if rr[i+2]["goal"][0]>rr[i]["goal"][0]:
                    z["damage_pairs"]+=1;z["damage_difference"]+=rr[i+2]["damage"]-rr[i]["damage"]
            for i in range(3):
                if rr[i+6]["goal"][1]>rr[i]["goal"][1]:
                    z["loss_pairs"]+=1;z["loss_reduction"]+=rr[i+6]["loss"]-rr[i]["loss"]
        stats[tag]=z
    save(RESULT/"shared-stream.json",dict(roots=len(ids),attempts=len(records),matched_main=3*len(ids),wall=time.monotonic()-clock,arms=stats))
if __name__=="__main__":(lock if sys.argv[1]=="lock" else run_study)()
