"""Supplement natural pinned-pile/draw-hook witnesses and a bounded late-act census."""
from argparse import ArgumentParser
from collections import Counter
from itertools import groupby
from time import perf_counter
import traceback

from chance_design import sample
from chance_paths import OUT, RAW, REPO, open_pin, pin, read, save, sha
from chance_pilot import classics, observed, probe
from chance_runtime import Runtime, p

TOP={"Headbutt","ThinkingAhead","Warcry","ForegoneConclusion"}
BOTTOM={"Forethought"}
HOOK={"HellraiserCard","UnceasingTop","Stratagem"}
DRAW={"BattleTrance","Offering","ShrugItOff","Finesse","FlashOfSteel","PommelStrike","Pillage"}
PREFER_DRAW={"BattleTrance","Offering","ShrugItOff","Finesse"}


def play_details(runtime, job):
    w,_,clock=runtime.run(dict(job,audit_root=False,chance_events=True,detail=True,search=True))
    f,=w["settled"]
    assert w["status"] in {"BattleVictory","Boss1Clear","Death"}
    assert len(w["rows"])==w["steps"]==len(f["actions"])==len(w["chance_events"])
    return w,f,clock


def original(runtime, job, fight):
    tape=[a[1] for a in fight["actions"]]
    proof,=runtime.proof.check([dict(job,audit_root=False,open=True,search=False,paired_audit=tape)])
    assert proof["status"]=="verified"
    assert [a[2] for a in fight["actions"]]==proof["actions"]
    assert all(proof[k]==fight[k] for k in ("hp","win","entry","potions","after","cs"))
    return proof


def late():
    file=REPO/"experiments/m1-rep-10a1/fight-entries.json"
    entries=[entry for entry in read(file) if entry["act"] in (2,3)]
    runtime=Runtime()
    receipts,errors=[],[]
    start=perf_counter()
    try:
        for r in entries:
            label=f'{r["seed"]}-{r["act"]}-{r["floor"]}'
            job=p.full(r["seed"],task="C",act=r["act"],floor=r["floor"],enc=r["enc"],room=r["room"],
                       prefix=r["prefix"],boss=r["boss"],pct=0,measure_prefix=True)
            try:
                w,f,clock=play_details(runtime,job)
                proof=original(runtime,job,f)
                kinds=Counter()
                for m in w["search_log"]:
                    stop=m["stats"]["reference_stop"]
                    kinds["queries"]+=1
                    kinds["unknown_draw_reference"]+=stop=="unknown_draw"
                    kinds["mechanism_reference"]+=stop=="mechanism_rng"
                    kinds["B"]+=not m["has_reference"] and m["count"]>=2 and stop in ("unknown_draw","mechanism_rng")
                    kinds["empty"]+=m["count"]==0
                    kinds["any_draw"]+=any(q.get("event")=="unknown_draw" for q in m["prefixes"])
                    kinds["any_mechanism"]+=any(q.get("event")=="mechanism_rng" for q in m["prefixes"])
                chance=[(step,w["rows"][step]["board"]["round"],event,binding)
                        for step,event,binding in w["chance_events"] if event in ("mechanism_rng","unknown_draw")]
                kinds["actual_reveals"]=len(chance)
                kinds["turns_with_multiple"]=sum(sum(1 for _ in rows)>1 for _,rows in groupby(chance,key=lambda r:r[1]))
                dest=RAW/"late"/(label+".json.gz")
                save(dest,dict(job=job,kind=kinds,fight=f,proof=proof,clock=clock,events=chance,world=w))
                receipts.append(dict(data=pin(dest),act=r["act"],enc=r["enc"],floor=r["floor"],counts=kinds,
                                     verified=True,seed=r["seed"]))
            except Exception:
                errors.append(dict(seed=r["seed"],act=r["act"],floor=r["floor"],enc=r["enc"],error=traceback.format_exc()))
                runtime.reset()
            print("late",label,len(receipts),len(errors),flush=True)
    finally:
        runtime.close()
    save(OUT/"late.json",dict(source=sha(file),attempted=len(entries),receipts=receipts,errors=errors,
                              wall_s=perf_counter()-start))


def source_candidates():
    files=read(OUT/"independent-plan.json.gz")["sources"]
    groups={key:[] for key in ("top","bottom","draw-hook")}
    for ref in files:
        pack=read(open_pin(ref))
        if "error" in pack:
            continue
        compact=pack["source"]["compact"]
        for fight,case in zip(compact["settled"],pack["fights"],strict=True):
            deck={compact["cards"][i]["kind"] for i in fight["deck"]}
            job=case["job"]
            signature=(job["seed"],len(job["prefix"]))
            if deck&TOP:
                groups["top"].append((signature,case,deck&TOP))
            if deck&BOTTOM:
                groups["bottom"].append((signature,case,deck&BOTTOM))
            if ("HellraiserCard" in deck and deck&DRAW) or any("UnceasingTop" in repr(x) for x in fight["before"]):
                groups["draw-hook"].append((signature,case,deck&HOOK))
    return {k:sorted(v,key=lambda q:q[0]) for k,v in groups.items()}


def pick_roots(kind, case, world, fight):
    # Only use fully native legal positions from the archived physical source.
    for step,data in enumerate(world["rows"]):
        board=data["board"]
        if kind=="draw-hook":
            if not (any(p[0]=="Hellraiser" for p in board["powers"]) or "UnceasingTop" in repr(board["relics"])):
                continue
            if not any(c["kind"] in PREFER_DRAW for c in board["hand"]):
                continue
        elif not board[kind]:
            continue
        job=case["job"].copy()
        prefix=[x[1] for x in fight["actions"][:step]]
        job["prefix"]=job["prefix"]+prefix
        yield (dict(id=f'{job["seed"]}-{len(job["prefix"])}-{kind}',job=job),board)


def effect(rollout):
    if not rollout.get("verified"):
        return []
    events=observed(rollout)["events"]
    return [x for x in events if x["kind"]=="unknown_draw" and x["binding"]["card"] in PREFER_DRAW and
            sum(max(0,e[1]) for e in x["enemies_after"])<sum(max(0,e[1]) for e in x["enemies_before"])]


def witnesses():
    targets=source_candidates()
    runtime=Runtime()
    saved=[]
    t=perf_counter()
    counts=Counter()
    errors=[]
    try:
        for kind,sources in targets.items():
            for _,case,hints in sources[:14]:
                if counts[kind]>=2:
                    break
                try:
                    world,fight,_=play_details(runtime,case["job"])
                    for root,board in pick_roots(kind,case,world,fight):
                        public,menu,_=runtime.fixed_menu(root)
                        assert public["board"]==board
                        reveals=[q for q in menu["prefixes"] if "event" in q and not q["prefix"] and (
                            kind!="draw-hook" or (q["event"]=="unknown_draw" and q["binding"]["card"] in PREFER_DRAW))]
                        if not reveals and kind!="draw-hook":
                            paths=[[menu["actor"]]]
                        else:
                            paths=[[q["reveal_action"]] for q in reveals[:2]]
                        successes=[]
                        for path in paths:
                            result=probe(runtime,kind,root,path,public,menu,8,False)
                            positive=[dict(key=q["key"],events=effect(q)) for q in result["rows"] if effect(q)]
                            if kind=="draw-hook" and not positive:
                                continue
                            assert all(q["verified"] for q in result["rows"])
                            proof_attempt=None
                            for v in result["rows"]:
                                if v["status"]!="FirstC":
                                    continue
                                route=dict(id="witness",path=path)
                                full,proof=runtime.rollout(root,route,v["key"],public,"P-H",short=False)
                                runtime.verify([(full,proof)])
                                if not full.get("verified") or len(full["actions"])<=len(v["actions"]):
                                    continue
                                tape=[a[1] for a in full["actions"][:len(v["actions"])+1]]
                                check=dict(root["job"],audit_root=False,open=True,search=False,
                                           paired_sample=v["key"],paired_audit=tape,chance_first_c=True)
                                rejected,=runtime.proof.check([check])
                                assert rejected["status"]=="crossed_first_c" and rejected["board"]==v["first_c"]["board"]
                                proof_attempt=dict(native_tape=tape,rejected=rejected)
                                break
                            dest=RAW/"engineering-supplement"/(root["id"]+f"-{path[0]}.json.gz")
                            save(dest,dict(data=result,draw_positive=positive,crossing_negative=proof_attempt))
                            saved.append(dict(data=pin(dest),root=root["id"],kind=kind,
                                              known_top=len(board["top"]),known_bottom=len(board["bottom"]),
                                              evidence=positive,crossed_first_c_rejected=proof_attempt is not None,
                                              verified=len(result["rows"])))
                            successes.append(dest)
                        if successes:
                            counts[kind]+=1
                            break
                except Exception:
                    errors.append(dict(kind=kind,job=case["job"],error=traceback.format_exc()))
                    runtime.reset()
            print("engineering supplement",kind,len(sources),counts[kind],flush=True)
    finally:
        runtime.close()
    save(OUT/"engineering-supplement.json",dict(candidates={k:len(v) for k,v in targets.items()},
         passes=counts,leases=saved,errors=errors,wall_s=perf_counter()-t))


def negative():
    from chance_analyze import dose_quote
    _,root,_=classics()[0]
    runtime=Runtime()
    try:
        public,menu,_=runtime.fixed_menu(root)
        key=sample(root,"illegal-replay-witness",0)
        good,check=runtime.rollout(root,dict(id="F",path=[menu["actor"]]),key,public,"P-A")
        runtime.verify([(good,check)])
        assert good["verified"] and "quote" in good
        false_index=len(public["menu"])+1
        bad,check=runtime.rollout(root,dict(id="illegal",path=[false_index]),key,public,"P-A")
        assert check is None and bad["status"]=="ConditionalIllegalAction"
        audit,=runtime.proof.check([dict(root["job"],open=True,search=False,audit_root=False,
                                         paired_sample=key,paired_audit=[false_index],chance_first_c=True)])
        assert audit["status"]=="illegal"
        assert dose_quote([good,bad],2) is None
        save(OUT/"failure-regression.json",dict(root=root["id"],key=key,index=false_index,
                                               physical=bad,independent=audit,k2_certified=False))
        print("illegal action rejected by both native paths; mixed K=2 quote withheld",flush=True)
    finally:
        runtime.close()


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("stage",choices=("late","witnesses","negative"))
    args=cli.parse_args()
    {"late":late,"witnesses":witnesses,"negative":negative}[args.stage]()
