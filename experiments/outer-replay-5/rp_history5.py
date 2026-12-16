"""RP4 correction. Old assessment rows are read exclusively for post hoc diagnostics."""
from domain5 import *
from collections import Counter,defaultdict
from statistics import fmean
from rp_run import put
from rp_chain import stream,old_record,point
from rp_features3 import metrics
from rp_check4 import accounted
from native22 import Proof

OUT=JOB/"history"
def history():
    d=old("chains/main.json.gz",FOUR)
    for fold in ("qualify","screen","confirm"):
        for owner,tbl in d["folds"][fold].items():
            for name,vals in tbl.items():
                assert metrics(vals["rows"])==vals["metrics"]
                for t in vals["rows"]:
                    yield fold,owner,name,t


def tail(b):
    t=next((v for v in b["native_counters"] if v[0]=="LizardTail"),None)
    return "absent" if not t else ("available" if t[1]==0 and t[2] else "spent")


def row(f,o,k,t):
    a,*bs=t["bouts"]
    key,actor=stream(t["tag"],t["seed"],t["index"])
    assert str(key)==t["key"] and actor==t["actor"]
    z=dict(fold=f,owner=o,id=k,index=t["index"],arm=o[0],seed=t["seed"],trace=t["trace"],
        hp_pre=a["before"]["hp"],hp_first=a["mark"]["hp"],hp_settled=a["after"]["hp"],
        first=a["mark"]["enemy"],start=a["entry"]["potions"],initial_tail=tail(a["entry"]),
        drinking=a["drink"],discard=a["discard"],over=bool(bs),won=t["win"])
    if bs:
        b,=bs
        assert a["after"]==b["before"] and b["before"]["hp"]==b["entry"]["hp"]
        z.update(hp_last=b["mark"]["hp"],last=b["mark"]["enemy"],z=b["mark"]["z"],
                 round=b["mark"]["rounds"],belt=b["entry"]["potions"],end_tail=tail(b["entry"]))
    return z


def summary():
    rows=[row(*r) for r in history()]
    out=dict(rows=rows,folds={},hp={},source=sha(FOUR/"results/chains/main.json.gz"))
    for fold in ("qualify","screen","confirm"):
        xs=[r for r in rows if r["fold"]==fold]
        reach=[x for x in xs if x["over"]]
        out["folds"][fold]=dict(n=len(xs),first=len(reach),entry_bottles=dict(Counter(str(len(x["start"])) for x in reach)),
            tail=dict(Counter(x["initial_tail"] for x in xs)),carried=sum(len(x["belt"]) for x in reach),
            initial=sum(len(x["start"]) for x in reach),drunk=sum(x["drinking"] for x in reach),
            discarded=sum(x["discard"] for x in reach),all_discard_chains=sum(bool(x["discard"]) for x in xs),
            kept_tail=sum(x["end_tail"]=="available" for x in reach))
    for part in ("H","M","M-2041022406"):
        sub=[x for x in reach if x["owner"].startswith(part)]
        out["hp"][part]=dict(n=len(sub),**{k:fmean(x[k] for x in sub) for k in ("hp_pre","hp_first","hp_settled","hp_last")})
    q=[x for x in reach if x["last"]=="QUEEN_BOSS"]
    high=[x for x in q if x["seed"]==2041022406 and x["hp_last"]>=80]
    out["queen"]=dict(n=len(q),seeds=dict(Counter(str(x["seed"]) for x in q)),high=len(high),
                       mean=fmean(x["z"] for x in high),wins=sum(x["won"] for x in high))
    print({k:v for k,v in out.items() if k!="rows"},flush=True)
    print(put(OUT/"correction.json.gz",out))


def extract(proof,record):
    w=record["world"]
    job=dict(seed=record["seed"],act2_replay=w["tape"],rp5_trace=True)
    if record.get("draw"):
        job["rp2_draw"]=record["draw"][1:]
    d,=proof.check([job])
    assert d["steps"]==w["steps"] and d["end"]==w["ov_end"]
    assert d["death"]==(record["status"]=="Death") and d["victory"]==(record["status"]=="Victory")
    fights=[f for f in w["settled"] if f["boss"]>=3]
    events=d["rp5_trace"]
    assert [[e["step"],e["id"],e["action"]] for e in events]==[a for f in fights for a in f["actions"]]
    for start,f in zip(d["rp5_opens"],fights,strict=True):
        assert start["board"]["hp"]==f["entry"] and start["enemy"]==f["enc"]
        assert start["boss"]==f["boss"] and start["step"]==f["entry_step"]
    assert d["rr_dead"]==w.get("rr_dead")
    return d


def changes(state,next_state):
    left=dict(zip(state["slots"],state["belt"],strict=True))
    right=dict(zip(next_state["slots"],next_state["belt"],strict=True))
    return ([[k,v] for k,v in left.items() if right.get(k)!=v],
            [[k,v] for k,v in right.items() if left.get(k)!=v])


def movements(events,after):
    moves=[]
    end=dict(belt=after["potions"],slots=after["potion_slots"])
    for a,b in zip(events,events[1:]+[end],strict=True):
        lost,added=changes(a,b)
        active=a["action"].startswith(("DrinkPotion","DiscardPotion"))
        if active or lost or added:
            moves.append(dict(step=a["step"],round=a["round"],action=a["action"],card=a["card"],belt=a["belt"],
                         slots=a["slots"],lost=lost,gained=added,after=b["belt"],next_slots=b["slots"],
                         boundary="settled" if b is end else "next"))
    return moves


def attribute(w,step):
    calls=[m for m in w["search_log"] if m["step"]<=step]
    if not calls:
        return dict(kind="no_call")
    m=calls[-1]
    key="chosen" if "chosen" in m else ("chance_override" if "chance_override" in m else None)
    return dict(kind=key or "actor_or_fallback",at=m["step"],turn=m["turn"],offset=step-m["step"],
        baseline=m["baseline_binding"],actor=m["actor"],chosen=m.get("chosen"),override=m.get("chance_override"),
        scores=m.get("scores"),options=[dict(actions=o["actions"],hp=o["end"]["hp"],terminal=o["end"].get("terminal"),
                      belt=o["end"].get("potions")) for o in m["options"]])


def replay(version,mode):
    gate(300000000)
    path=JOB/version/"backend.json"
    binary=read(path)["proof3"] if path.exists() else read(JOB/version/"proof.json")["binary"]
    proof=Proof(open_pin(binary),False)
    results=[]
    rosters={}
    try:
        for f,o,k,t in history():
            a=t["bouts"][0]
            if mode=="four" and (f!="confirm" or len(t["bouts"])!=2 or not a["discard"]):
                continue
            if mode=="all" and not (len(t["bouts"])==2 or a["discard"]):
                continue
            assert mode in ("four","all")
            ix=t["index"]
            file=OUT/f"{version}-{f}"/k/(str(ix)+".json.gz")
            if file.exists():
                results.append(read(file))
                continue
            r=old_record(t["ref"])
            assert r["verified"] and sig(r["world"]["tape"])==t["trace"]
            accounted(t["profile"],r)
            d=extract(proof,r)
            w=r["world"]
            events=d["rp5_trace"]
            e1=[e for e in events if e["boss"]==3]
            e2=[e for e in events if e["boss"]==4]
            assert e1[0]["hp"]==a["mark"]["hp"]
            if e2:
                assert e2[0]["hp"]==t["bouts"][1]["mark"]["hp"]
            moves=movements(e1,a["after"])
            for m in moves:
                m["decision"]=attribute(w,m["step"])
            assert a["drink"]==sum(m["action"].startswith("DrinkPotion") for m in moves)
            assert a["discard"]==sum(m["action"].startswith("DiscardPotion") for m in moves)
            out=dict(**row(f,o,k,t),origin=t["ref"],witness=binary,actions=len(events),trace5=sig(d),
                moves=moves,first_belt=e1[0]["belt"],after_belt=a["after"]["potions"],
                last_belt=e2[0]["belt"] if e2 else None,terminal=d["rr_dead"],
                end_round=d["rr_round"],deaths=d["death"])
            if f=="confirm" and len(t["bouts"])==2 and a["discard"]:
                out["trace_file"]=put(file.with_name(str(ix)+"-trace.json.gz"),d)
                print(k,ix,[(m["action"],m["lost"],m["gained"]) for m in moves],flush=True)
            if e2 and out["last"]=="QUEEN_BOSS":
                out["queen"]=e2
            put(file,out)
            results.append(out)
            if len(results)%50==0:
                print(len(results),flush=True)
                gate(90000000)
    finally:
        proof.close()
    print(len(results),put(OUT/(mode+".json.gz"),results),flush=True)


if __name__=="__main__":
    if sys.argv[1]=="summary":
        summary()
    else:
        replay(*sys.argv[1:])
