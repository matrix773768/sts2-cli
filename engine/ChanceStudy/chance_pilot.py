"""Witness native resolution and first-C stops on classic and historical random routes."""
from argparse import ArgumentParser
from collections import Counter
from time import perf_counter
import traceback

from chance_design import development, rank, sample
from chance_paths import OUT, RAW, REPO, SEARCH, open_pin, pin, read, save
from chance_runtime import POLICIES, Runtime
from search_census import root as census_root


CLASSIC = [
    ("Vantom", "01", "S03", "unknown draw; BattleTrance"),
    ("Phrog", "05", "S03", "death/spawn"),
    ("Colony", "04", None, "generated card; InfernalBlade"),
]
HISTORIC = {
    "4294900376:82:9": ("Cinder", [2, 0]),
    "4294900569:159:10": ("ShrugItOff", [1, 3]),
    "4294900039:140:1": ("random EndTurn", [2]),
    "4294900264:159:0": ("Cinder", [4]),
    "4294900505:119:12": ("BattleTrance", [3]),
}


def historical():
    refs = read(SEARCH / "census.json")["files"]
    result = []
    pots = []
    for ref in refs:
        for fight in read(open_pin(ref)):
            for row in fight.get("rows", []):
                key = f'{fight["job"]["seed"]}:{len(fight["job"]["prefix"])}:{row["step"]}'
                if key in HISTORIC:
                    label,path = HISTORIC[key]
                    result.append((label,census_root(fight,row,"Engineering","published"),path))
                if row["barriers"].get("mechanism_rng/potion/immediate"):
                    pots.append(census_root(fight,row,"Engineering","potion"))
    pots.sort(key=lambda r:rank("engineering-potion",r["id"]))
    return result + [("random potion",r,None) for r in pots[:8]]


def classics():
    result=[]
    history=REPO/"experiments/m1-rep-12j-hard-learn/review"
    for label,num,scene,description in CLASSIC:
        case=read(history/f"case-{num}/witness.json.gz")
        for s in case["scenes"]:
            if scene is not None and scene!=s["scene"]:
                continue
            if label=="Colony" and not any(c["kind"]=="InfernalBlade" for c in s["board"]["hand"]):
                continue
            job=dict(case["entry"]["job"])
            job["prefix"]=job["prefix"]+s["prefix"]
            row=dict(id=f'{label}-{s["scene"]}',job=job,panel="Engineering",historic_scene=s["scene"],
                     historical_public=dict(board=s["board"],menu=s["menu"]))
            result.append((description,row,None))
    return result


def event_paths(label, fixed, menu, public):
    if fixed:
        return [fixed]
    events=[p for p in menu["prefixes"] if "event" in p]
    if label=="random potion":
        events=[p for p in events if not p["prefix"] and p["binding"]["kind"]=="potion"
                and p["event"]=="mechanism_rng"]
    elif "InfernalBlade" in label:
        events=[p for p in events if p["binding"]["card"]=="InfernalBlade"]
    elif label=="consecutive":
        events=[p for p in events if not p["prefix"] and p["binding"]["kind"] in ("card","potion")]
    else:
        events=[p for p in events if not p["prefix"]]
    return list(dict.fromkeys(tuple(p["prefix"]+[p["reveal_action"]]) for p in events))[:2]


def stable(row):
    return {k:row.get(k) for k in ("status","first_c","terminal","actions","quote","b40","witness")}


def observed(row):
    data=row["witness"]
    root=data["public"]["board"]
    trace=[]
    before=data["inputs"]
    for step,stop,binding in data["events"]:
        if stop not in ("unknown_draw","mechanism_rng"):
            continue
        b=before[step]["board"]
        next_=before[step+1]["board"] if step+1<len(before) else (
            row.get("first_c",{}).get("board") or {})
        trace.append(dict(step=step,kind=stop,binding=binding,round=b["round"],next_round=next_.get("round"),
                          hand_before=[c["kind"] for c in b["hand"]],
                          hand_after=[c["kind"] for c in next_.get("hand",[])],
                          hp_before=b["hp"],hp_after=next_.get("hp",row.get("hp")),
                          energy_before=b["energy"],energy_after=next_.get("energy"),
                          enemies_before=[(x["kind"],x["hp"],x["intent"]) for x in b["enemies"]],
                          enemies_after=[(x["kind"],x["hp"],x["intent"]) for x in next_.get("enemies",[])],
                          choice_before=b["choice"],choice_after=next_.get("choice"),potions=b["potions"]))
    same_turn=[(a["step"],b["step"]) for a,b in zip(trace,trace[1:]) if a["round"]==b["round"]]
    return dict(events=trace,same_turn=same_turn,known_top=len(root["top"]),known_bottom=len(root["bottom"]))


def probe(runtime,label,root,path,public,menu,key_count,all_policies):
    selection=dict(id="witness",path=list(path))
    rows=[]
    seconds=0
    policies=list(POLICIES) if all_policies else ["P-H"]
    for i in range(key_count):
        key=sample(root,"engineering",i)
        for policy in policies:
            base,check=runtime.rollout(root,selection,key,public,policy,witness=True,
                                       score_b40=runtime.b40 is not None and policy=="P-H")
            if check is None:
                rows.append(dict(base,verified=False))
                continue
            proof_buffer=[(base,check)]
            if i==0:
                for mode in (["order"] if len(public["board"]["bag"])>1 else []) + [
                        "rng", sample(root,"perturb-paired",1)]:
                    alt,_=runtime.rollout(root,selection,key,public,policy,witness=True,perturb=mode,
                                          score_b40=runtime.b40 is not None and policy=="P-H")
                    # Generation/transport measurements do not form part of the decision.
                    for row in (base,alt):
                        for query in row["witness"]["menus"]:
                            query.pop("generation_ns",None)
                    assert stable(base)==stable(alt),(label,root["id"],policy,mode)
                    base.setdefault("invariance",[]).append(mode)
            seconds+=runtime.verify(proof_buffer)
            base["observed"]=observed(base)
            rows.append(base)
    return dict(label=label,root=root,path=path,menu=menu,public=public,rows=rows,proof_s=seconds)


def main(extra):
    runtime=Runtime(b40=True)
    dev=development()["roots"]
    plan=classics()+historical()
    if extra:
        plan += [("consecutive",r,None) for r in dev if r["census"]["reference_barrier"]["binding"]["kind"]
                 in ("card","potion")][:extra]
    save(OUT/"engineering-plan.json",dict(roots=plan,keys="engineering",extra=extra))
    receipts=[]
    summary=[]
    elapsed=perf_counter()
    try:
        for idx,(label,root,fixed) in enumerate(plan):
            try:
                public,menu,_=runtime.fixed_menu(root)
                if "historical_public" in root:
                    for k,v in root["historical_public"].items():
                        assert public[k]==v,(root["id"],k)
                for number,path in enumerate(event_paths(label,fixed,menu,public)):
                    out=RAW/"engineering"/f"{idx:03}-{number}.json.gz"
                    summary_row=probe(runtime,label,root,path,public,menu,4 if label!="consecutive" else 3,
                                      label!="consecutive")
                    save(out,summary_row)
                    receipts.append(pin(out))
                    for row in summary_row["rows"]:
                        o=row.get("observed",{})
                        summary.append(dict(label=label,root=root["id"],file=receipts[-1]["path"],
                                            path=list(path),policy=row["policy"],key=row["key"],
                                            status=row["status"],verified=row.get("verified",False),
                                            events=o.get("events",[]),same_turn=o.get("same_turn",[]),
                                            known_top=o.get("known_top"),known_bottom=o.get("known_bottom"),
                                            checked=row.get("invariance",[]),value=row.get("quote"),hp=row.get("hp"),
                                            failure=row.get("failure")))
                print("engineering",idx+1,len(plan),label,root["id"],len(event_paths(label,fixed,menu,public)),flush=True)
            except Exception:
                summary.append(dict(label=label,root=root["id"],error=traceback.format_exc()))
                print(summary[-1]["error"][-1800:],flush=True)
                runtime.reset()
    finally:
        runtime.close()
    save(OUT/"engineering.json",dict(files=receipts,stats=Counter(r.get("status","error") for r in summary),
         rows=summary,wall_s=perf_counter()-elapsed))
    print("engineering totals",len(summary),Counter(r.get("status","error") for r in summary),flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--extra",type=int,default=24)
    main(cli.parse_args().extra)
