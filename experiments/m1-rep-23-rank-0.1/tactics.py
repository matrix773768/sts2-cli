"""Trace selected FULL fights and test single legal interventions at paired public roots."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from hashlib import sha256
import re
from time import perf_counter
import traceback

import numpy as np

from run import ROOT, open_pin, output, pin, read, save
from rank_inventory import read_gzip
import rank_native as native
from act2_query import Standard
from native22 import p
from official20 import ARM

HAND=re.compile(r"PlayCard \{ hand_idx: (\d+), target: (None|Some\((\d+)\)) \}")
SEED_PLAN=(
    ("case-01",10,"ShrugItOff","Breakthrough","E","loss"),
    ("case-01",10,"ShrugItOff","Breakthrough","E","gain"),
    ("case-01",10,"ShrugItOff","Breakthrough","N","neutral"),
    ("case-01",17,"ColossusCard","Anger","E","loss"),
    ("case-01",17,"ColossusCard","Anger","E","gain"),
    ("case-01",17,"ColossusCard","Anger","E","neutral"),
    ("case-03",21,"Armaments","BodySlam","N","gain"),
    ("case-08",23,"EvilEye","Skip","N","neutral"),
    ("case-08",25,"TrueGrit","Skip","E","loss"),
    ("case-08",25,"BloodWall","Skip","N","neutral"),
    ("case-11",25,"Taunt","PerfectedStrike","E","gain"),
    ("case-11",25,"BloodWall","PerfectedStrike","E","neutral"),
)


@lru_cache(maxsize=8)
def shard(path,digest,size):
    return read_gzip(dict(path=path,sha256=digest,bytes=size))


def raw_item(ref,position,option):
    return shard(ref["path"],ref["sha256"],ref["bytes"])[position]["options"][option]


def gain_bucket(gain):
    return "gain" if gain>=3 else "loss" if gain<=-3 else "neutral"


def select_cases(cases):
    roots={(r["menu"]["review_case"],r["menu"]["floor"]):r for r in cases}
    contrasts=[]
    for case,floor,focus,reference in (SEED_PLAN[0][:4],SEED_PLAN[3][:4]):
        row=roots[case,floor]
        cards=[c["kind"] if c else "Skip" for c in row["menu"]["cards"]]
        a,b=cards.index(focus),cards.index(reference)
        ordered=next(p for p in row["estimates"]["E"]["pairs"] if {p["a"],p["b"]}=={a,b})
        gain=ordered["gain"] if ordered["a"]==a else -ordered["gain"]
        ci=ordered["ci"] if ordered["a"]==a else [-x for x in reversed(ordered["ci"])]
        folds=[g[1][b]-g[1][a] for g in row["fold_loss"]]
        if gain<=-2 and ci[1]<0 and max(folds)<0:
            contrasts.append(dict(case=case,floor=floor,focus=focus,reference=reference,gain=gain,ci=ci,fold_gain=folds))
    settings=[]
    if not contrasts:
        return settings,contrasts
    used=set()
    for case,floor,focus,reference,tier,wanted in SEED_PLAN:
        row=roots[case,floor]
        menu=row["menu"]
        cards=[c["kind"] if c else "Skip" for c in menu["cards"]]
        option,comparison=cards.index(focus),cards.index(reference)
        pool=[(item,float(item["options"][comparison]["L"]-item["options"][option]["L"]))
              for item in row["keys"] if item["scenario"]["tier"]==tier
              and (menu["id"],option,item["scenario"]["key"]) not in used]
        matching=[(r,gain) for r,gain in pool if gain_bucket(gain)==wanted]
        admitted=matching or pool
        center=float(np.median([g for _,g in admitted]))
        ordered=sorted(admitted,key=lambda x:(abs(x[1]-center),x[0]["scenario"]["key"]))
        first,delta=ordered[0]
        for trial,gain in ordered[:16]:
            evidence=raw_item(trial["proof"],trial["position"],option)
            if any(c["kind"]==focus for c in evidence["entry"]["initial"]["board"]["hand"]):
                first,delta=trial,gain
                break
        used.add((menu["id"],option,first["scenario"]["key"]))
        settings.append(dict(index=len(settings),case=case,floor=floor,menu=menu,focus=focus,reference=reference,
                             option=option,comparison=comparison,desired_stratum=wanted,stratum=gain_bucket(delta),
                             matched_gain=delta,condition=first))
    return settings,contrasts


def collect(lab,seed,query,**extra):
    original=lab.bridge
    lab.bridge=lab.lab
    try:
        world,info=lab.run(p.full(seed,infer=True,extended=True,act2_chance=True,outer_query=query,**extra),ARM)
    finally:
        lab.bridge=original
    return world,lab.prove_battle(seed,query,ARM,world,info)


def card_in_play(action,board):
    match=HAND.fullmatch(action)
    return board["hand"][int(match.group(1))] if match else None


def focus_points(rows,proof,focus):
    queries={r["step"]:r for r in proof["queries"]}
    short_c={r["step"]:r for r in proof["conditional_C"]}
    short_b={r["step"]:r for r in proof["conditional_B"]}
    points=[]
    for step,row in enumerate(rows):
        board=row["board"]
        if not any(c["kind"]==focus for c in board["hand"]):
            continue
        allowed={a[2]:m for a,m in zip(row["physical"],row["menu"],strict=True)}
        assert row["native"] in allowed
        actor=sorted(zip(allowed,row["logits"],strict=True),key=lambda e:(-e[1],e[0]))
        legal=[i for i,m in allowed.items() if (card_in_play(m,board) or {}).get("kind")==focus]
        turn=board["round"]
        planned=queries.get(step)
        b=short_b.get(step)
        c=short_c.get(step)
        incoming=sum(e["attack"][0]*e["attack"][1] for e in board["enemies"] if e["hp"]>0 and e["attack"])
        played=row["native"] in legal
        later=False
        destroyed=False
        if step+1<len(rows):
            enemy_before={i for i,e in enumerate(board["enemies"]) if e["hp"]>0}
            next_board=rows[step+1]["board"]
            enemy_after={i for i,e in enumerate(next_board["enemies"]) if e["hp"]>0}
            # Compare counts because some formations compact enemy slots.
            destroyed=len(enemy_before)>len(enemy_after) and next_board["round"]==turn
        for later_row in rows[step+1:]:
            if later_row["board"]["round"]!=turn:
                break
            picked=later_row["menu"][later_row["chosen"]]
            if (card_in_play(picked,later_row["board"]) or {}).get("kind")==focus:
                later=True
                break
        choices=[]
        if played and step+1<len(rows) and rows[step+1]["board"].get("choice"):
            nxt=rows[step+1]
            choices=dict(state=nxt["board"]["choice"],selected=nxt["menu"][nxt["chosen"]],legal=nxt["menu"])
        options=planned.get("options",[]) if planned else []
        scores=planned.get("scores",[]) if planned else []
        o96=[dict(path=o["actions"],score=scores[j] if j<len(scores) else None)
             for j,o in enumerate(options) if o["actions"] and o["actions"][0] in legal]
        c_focus=[dict(candidate=o,quote=c["estimates"].get(o["id"])) for o in c["candidates"]
                 if o["path"] and o["path"][0] in legal] if c else []
        starts=[pr for pr in planned.get("prefixes",[]) if (pr.get("prefix") or [None])[0] in legal] if planned else []
        points.append(dict(step=step,turn=turn,board=board,focus_legal=legal,legal={str(k):v for k,v in allowed.items()},actor=actor,
             focus_rank=[i+1 for i,(a,_) in enumerate(actor) if a in legal],
             actual=row["native"],played=played,later_in_turn=later,actual_eliminates_enemy=destroyed,
             inbound=incoming,unblocked=max(0,incoming-board["block"]),followup_choice=choices,
             o96=o96,barriers=starts,search=planned,b_quote=b,c_quote=c,c_focus=c_focus))
    return points


def observe_one(job):
    condition=job["condition"]
    before=perf_counter()
    archived=raw_item(condition["proof"],condition["position"],job["option"])
    lab=native.get_lab()
    world,verified=collect(lab,archived["seed"],archived["query"],detail=True)
    assert verified["verified"] and archived["verified"]
    assert archived["actions"]==verified["actions"] and archived["hp"]==verified["hp"] and archived["entry"]==verified["entry"]
    rows=[r for r in world["rows"] if "physical" in r]
    assert len(rows)==len(verified["actions"]) and rows[0]["board"]==verified["entry"]["initial"]["board"]
    points=focus_points(rows,verified,job["focus"])
    path=output()/"traces"/f'{job["index"]:02}.json.gz'
    native.write_gzip(path,dict(request=job,proof=verified,actor_rows=rows,points=points))
    counters=dict(turns=len({r["turn"] for r in points}),points=len(points),legal=sum(bool(r["focus_legal"]) for r in points),
                  acted=sum(r["played"] for r in points),witnesses=sum(bool(r["search"]) for r in points),
                  o96=sum(bool(r["o96"]) for r in points),c=sum(bool(r["c_focus"]) for r in points))
    print("observed",job["index"],job["case"],job["focus"],job["stratum"],counters,flush=True)
    return dict(index=job["index"],trace=pin(path),seconds=perf_counter()-before,stats=counters)


def points_for_counters(observed):
    opts=[]
    for r in observed["records"]:
        trace=read_gzip(r["trace"])
        requested=trace["request"]
        for pt in trace["points"]:
            if (not pt["focus_legal"] or pt["actual"] in pt["focus_legal"] or pt["unblocked"]<3
                    or pt["actual_eliminates_enemy"] or not pt["search"]):
                continue
            focus=requested["focus"]
            # Favor a concrete tactical conflict over surplus block or immediate lethal.
            score=(not pt["later_in_turn"],focus in ("ColossusCard","ShrugItOff","TrueGrit","Taunt"),pt["unblocked"],
                   -pt["step"],-requested["index"])
            priced=any(r["score"] is not None for r in pt["o96"]) or any(x["quote"] is not None for x in pt["c_focus"])
            opts.append((score,dict(trace=r["trace"],focus=focus,step=pt["step"],point=pt,case=requested["case"],
                floor=requested["floor"],seed=trace["proof"]["seed"],prefix=trace["proof"]["actions"][:pt["step"]],
                outer_query=trace["proof"]["query"],alternative=pt["focus_legal"][0],control=pt["actual"],priced=priced)))
    opts.sort(reverse=True,key=lambda x:x[0])
    answer=[]
    seen=set()
    wanted={False,True}
    for _,item in opts:
        key=(item["case"],item["floor"],item["focus"])
        if item["priced"] in wanted and key not in seen:
            wanted.remove(item["priced"])
            seen.add(key)
            answer.append(item)
    for _,item in opts:
        key=(item["case"],item["floor"],item["focus"])
        if key not in seen and len(answer)<3:
            seen.add(key)
            answer.append(item)
    return answer


def counter_task(task):
    index,root,keys=task
    results=[]
    for draw,k in keys:
        pair={}
        spawned=dict(root["outer_query"],rank01_root=dict(prefix=root["prefix"],key=k))
        for label,choice in (("control",root["control"]),("defense",root["alternative"])):
            lab=native.get_lab()
            lab.check.cache=False
            try:
                world,proof=collect(lab,root["seed"],spawned,audit_force=[choice])
                assert proof["verified"] and proof["actions"][0]==choice
                assert proof["entry"]["initial"]["board"]==root["point"]["board"]
                menu=proof["entry"]["initial"]["legal"]
                assert all(menu[int(i)]==m for i,m in root["point"]["legal"].items())
                pair[label]=dict(Y=proof["hp"] if proof["win"] else 0,win=proof["win"],
                                 potions=proof["fight"]["potions"],native_s=proof["seconds"],
                                 proof_s=proof["proof_s"],proof=proof)
            except (AssertionError,RuntimeError,OSError,KeyError) as err:
                pair[label]=dict(error=repr(err),trace=traceback.format_exc())
                if isinstance(err,(RuntimeError,OSError)):
                    native.cleanup()
        results.append(dict(index=draw,key=k,arms=pair))
    return index,results


def counter_summary(results):
    good=[r for r in results if all("error" not in a for a in r["arms"].values())]
    if not good:
        return dict(pairs=0)
    y=np.asarray([[r["arms"][k]["Y"] for k in ("control","defense")] for r in good])
    diff=y[:,1]-y[:,0]
    boot=np.random.default_rng(23135).integers(len(diff),size=(12000,len(diff)))
    return dict(pairs=len(diff),gain=float(diff.mean()),ci=np.percentile(diff[boot].mean(1),[2.5,97.5]).tolist(),
                y=y.mean(0).tolist(),wins=[sum(r["arms"][k]["win"] for r in good) for k in ("control","defense")],
                n_live_better=int((diff>0).sum()),n_live_worse=int((diff<0).sum()),
                native_s=sum(a["native_s"] for r in good for a in r["arms"].values()),
                proof_s=sum(a["proof_s"] for r in good for a in r["arms"].values()))


def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument("reliability")
    arg.add_argument("--observe")
    arg.add_argument("--counter-build")
    arg.add_argument("--workers",type=int,default=6)
    args=arg.parse_args()
    begin=perf_counter()
    report=ROOT/args.reliability/"result.json"
    checked=read(report)
    cases=read_gzip(checked["cases"])
    plan_path=output()/"plan.json"
    for n in ("runtime","traces"):
        (output()/n).mkdir()
    if args.observe is None:
        selected,trigger=select_cases(cases)
        parents=read(open_pin(checked["witness"]))
        witness=read(open_pin(parents["plan"]))
        save(plan_path,dict(reliability=pin(report),selected=selected,trigger=trigger,skip_gate=checked["tactics_gate"]))
        records=[]
        if selected:
            with ProcessPoolExecutor(max_workers=args.workers,initializer=native.startup,
                                     initargs=((open_pin(witness["binary"]),open_pin(witness["verifier"])),)) as pool:
                work=[pool.submit(observe_one,r) for r in selected]
                records=[r.result() for r in as_completed(work)]
        records.sort(key=lambda r:r["index"])
        save(output()/"result.json",dict(plan=pin(plan_path),records=records,trigger=trigger,wall_s=perf_counter()-begin))
        return
    observed_ref=ROOT/args.observe/"result.json"
    observed=read(observed_ref)
    roots=points_for_counters(observed)
    assert roots and args.counter_build
    artifact_ref=ROOT/args.counter_build/"artifact.json"
    artifact=read(artifact_ref)
    tasks=[]
    for j,root in enumerate(roots):
        stamps=[(i,int.from_bytes(sha256(
                    f'RANK-0.1/counter/{root["seed"]}/{root["floor"]}/{root["outer_query"]["key"]}/{root["step"]}/{i}'.encode()
                ).digest()[:8],"little"))
                for i in range(16)]
        assert len({k for _,k in stamps})==16 and all(k!=root["outer_query"]["key"] for _,k in stamps)
        tasks.extend((j,root,stamps[i:i+4]) for i in range(0,16,4))
    save(plan_path,dict(reliability=pin(report),observations=pin(observed_ref),build=pin(artifact_ref),
                        roots=roots,key_count=16,keys=[(j,k) for j,_,k in tasks]))
    gathered={i:[] for i in range(len(roots))}
    with ProcessPoolExecutor(max_workers=args.workers,initializer=native.startup,
                             initargs=((open_pin(artifact["collector"]["binary"]),open_pin(artifact["verifier"]["binary"])),)) as pool:
        for j,rows in pool.map(counter_task,tasks):
            gathered[j].extend(rows)
    results=[]
    for j,root in enumerate(roots):
        rows=sorted(gathered[j],key=lambda r:r["index"])
        dest=output()/"traces"/f"{j:02}.json.gz"
        native.write_gzip(dest,dict(root=root,rows=rows))
        summary=counter_summary(rows)
        results.append(dict(root=j,evidence=pin(dest),**summary))
        print("counter",root["case"],root["floor"],root["focus"],root["step"],summary,flush=True)
    save(output()/"result.json",dict(plan=pin(plan_path),results=results,wall_s=perf_counter()-begin))


if __name__=="__main__":
    main()
