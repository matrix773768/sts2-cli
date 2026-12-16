"""Isolated 3-way native combat assays. The simulated assessment never alters its parent."""
from domain5 import *
from rp_query import ARM,p,validate_policy,perf_counter,runtime20
from rp_chain import Lab2,point,FIX,verify_finish,old_record,put
from rp_marks import AEON,TEST,QUEEN,progress,NAMES
from rp_features3 import tail
from rp_check4 import accounted
from collections import Counter

ENEMIES=(AEON,QUEEN,TEST)
BUILD="stage5a"
DEFAULT="full-no-manual"
CROSS=runtime20.crosscheck_query


def source_ok(state):
    assert state["phase"]=="MapChoice" and state["act"]==3 and state["ascension"]==10
    assert len(state["moves"])==1 and state["hp"]>0


def belt(source,strip):
    return [(s,k) for s,k in zip(source["potion_slots"],source["potions"],strict=True)
            if not strip or k=="FairyInABottle"]


def request(source,row,seed,tape,enemy,k,tag,mode):
    source_ok(source)
    assert enemy in ENEMIES and mode in (DEFAULT,"low-no-manual","full-actual","actual-actual")
    # Same engine and internal actor keys across resource variants within an enemy.
    # A different source world, fold or enemy owns a disjoint key namespace.
    identity=["rp5/single-v1",tag,seed,enemy,k]
    key=int(sig(identity+["battle"])[:16],16)
    actor=int(sig(identity+["actor"])[:16],16)%2100000000+12345
    if tag=="entry-control":
        from rp_chain import stream
        key,actor=stream("rp5-entry-control",seed,k)
    assert actor!=seed and key!=actor
    hp="full" if mode.startswith("full") else ("actual" if mode=="actual-actual" else max(1,source["max"]//2))
    q=dict(act2_standard=True,rp_glory=True,rp5_single=True,rp5_no_manual=mode.endswith("-no-manual"),
           prefix=tape[:row["step"]],enc=enemy,hp=hp,key=key)
    return q,actor


def cross(launch,q):
    assert q["rp5_single"] and q["rp_glory"] and q["enc"] in ENEMIES and not q.get("rr_last")
    s=launch["source"]
    a=launch["entered"]
    assert s["act"]==3 and s["ascension"]==10
    assert launch["rr_stage"]==3 and launch["room"]=="Boss"
    x=launch["rp5"]
    assert x["no_manual"]==q["rp5_no_manual"] and x["protocol"]=="glory-first-v1" and x["key"]==q["key"]
    assert all(z in {k for k,h,m in x["roster"]} for z in NAMES[q["enc"]])
    expected=belt(s,q["rp5_no_manual"])
    assert belt(a,False)==expected
    # Reuse the stock equality checks, permitting only a pre-specified belt intervention.
    planned=dict(s,potion_slots=[slot for slot,k in expected],potions=[k for slot,k in expected])
    CROSS(dict(launch,source=planned),q)
    assert launch["initial"]["board"]["hp"]>0


def result_check(proof,offers,actor,source):
    q=proof["query"]
    root=proof["entry"]
    cross(root,q)
    assert proof["verified"] and not proof["invalid"]
    assert all(source[k]==v for k,v in root["source"].items())
    assert proof["seed"]!=actor and actor!=q["key"]
    actual=proof["actual_proof"]
    assert actual["outer_root"]==root and actual["outer_after"]==proof["after"]
    f=proof["fight"]
    assert f["entry"]==actual["entry"]==root["initial"]["board"]["hp"]
    assert f["enc"]==q["enc"]==root["encounter"] and f["boss"]==3
    assert f["win"]==actual["win"] and f["hp"]==actual["hp"]
    assert actual["actions"]==[t[2] for t in f["actions"]]
    counts=validate_policy(dict(act=3,tier="Boss"),
        dict(proof=dict(proof,seed=actor),search_offers=offers),"o96")
    verified={}
    for k in "bc":
        samples=[s for r in proof["conditional_"+k.upper()] for s in r["samples"]]
        verified[k+"_submitted"]=sum(not s.get("failure") for s in samples)
        verified[k+"_passed"]=sum(bool(s["verified"]) for s in samples)
    accounted(counts,dict(proof=dict(counts=verified),
                result={k+"_receipts":proof["conditional_"+k.upper()] for k in "bc"}))
    z=progress(q["enc"],root["rp5"]["roster"],actual.get("ov_enemies"),f["win"])
    return z,dict(counts)


def measure(lab,origin,enemy,k,tag,mode=DEFAULT):
    check()
    t0=perf_counter()
    c0=lab.cpu()
    w=origin["world"]
    seed=origin["seed"]
    row=point(w)
    source=row["ov_pre"]
    q,actor=request(source,row,seed,w["tape"],enemy,k,tag,mode)
    job=p.full(actor,infer=True,extended=True,outer_query=q,act2_chance=True)
    stream=lab.begin_exchange(job,ARM)
    req,score,extra,clocks=next(stream)
    assert req["rp2_guard"]
    result=lab.bridge.run(dict(req,seed=seed),score,extra,clocks)
    try:
        stream.send(result)
    except StopIteration as done:
        world,data=done.value
    else:
        raise AssertionError("unexpected additional exchange")
    c1=lab.cpu()
    assert lab.glory_proof and lab.who==FIX
    lab.check=lab.glory_proof
    # Each worker is single-threaded and exclusively serves assays.
    assert runtime20.crosscheck_query is CROSS
    runtime20.crosscheck_query=cross
    try:
        proof=runtime20.Lab.prove_battle(lab,seed,q,ARM,world,data)
    finally:
        runtime20.crosscheck_query=CROSS
        lab.check=lab.outer_proof
    offers=world["tp8_offers"]
    if not proof["verified"]:
        raise RuntimeError(("unresolved",proof["status"],seed,tag,enemy,k))
    z,counts=result_check(proof,offers,actor,source)
    fix=verify_finish(world)
    init=proof["entry"]
    f=proof["fight"]
    if not f["win"]:
        assert world["rr_dead"]==proof["actual_proof"]["ov_enemies"]
    assert world["rr_entries"]==[[0,enemy,3,init["rp5"]["roster"]]]
    final=proof["after"]
    assert final["hp"]==f["hp"] or not f["win"]
    out=dict(seed=seed,actor=actor,key=str(q["key"]),enemy=enemy,k=k,tag=tag,mode=mode,
       before=sig(source),step=row["step"],assigned=init["entry_hp"],hp=f["entry"],end=f["hp"],
       max_hp=source["max"],potions=len(init["initial"]["board"]["potions"]),after=final["potions"],
       tail=tail(final),fairy="FairyInABottle" in final["potions"],actions=len(proof["actions"]),
       trace=sig(proof["actions"]),profile=counts,fix=fix,wall=perf_counter()-t0,play_cpu=c1-c0,proof_cpu=lab.cpu()-c1,**z)
    return dict(label=out,proof=proof,offers=offers)
