"""Do not infer a target preference from an action unless the other target was legal."""
from domain5 import *
from rp_mechanism5 import *
from rp_panels5 import TACT
from collections import Counter

def targets(r,diag):
    w=r["world"]
    records=[]
    for e in diag["rp5_trace"]:
        if e["boss"]!=4 or e["enemy"]!="QUEEN_BOSS":
            continue
        action=e["action"]
        if not action.startswith("PlayCard") or "target: Some(" not in action:
            continue
        living={k for k,h,c in e["units"] if h>0}
        if "TorchHeadAmalgam" not in living or "Queen" not in living:
            continue
        assert [v[0] for v in e["units"]]==["TorchHeadAmalgam","Queen"]
        target=int(re.search(r"target: Some\((\d+)\)",action)[1])
        swap=action.replace(f"target: Some({target})",f"target: Some({1-target})")
        a={s:i for i,s in e["menu"]}
        assert a[action]==e["id"]
        step=e["step"]
        offer=next(t for t in reversed(w["search_log"]) if t["step"]<=step)
        counters=[o["actions"][0] for o in offer["options"]] if offer["step"]==step else None
        records.append(dict(round=e["round"],step=step,hand=e["card"],target=target,swap=swap in a,
            actor=offer["actor"] if offer["step"]==step else None,applied=e["id"],other=a.get(swap),
            direct=offer["step"]==step,candidates=counters,first=a.get(swap) in counters if counters is not None else None))
    return records


def run():
    gate(200000000)
    proof=Proof(open_pin(read(JOB/"stage5b/backend.json")["proof3"]),False)
    records=[]
    try:
        for ref in read(OUT/"mechanisms.json.gz")["rows"]:
            row=read(open_pin(ref))
            if "queen" not in row:
                continue
            r=old_record(row["ref"])
            d=extract(proof,r)
            assert sig(d)==row["binding"]
            trace=targets(r,d)
            assert len(trace)==sum(row["queen"]["aim"].values())
            records.append(dict(ref=ref,seed=row["seed"],hp=row["hp_last"],detail=trace))
            if len(records)%40==0:
                gate(90000000)
                print(len(records),now(),flush=True)
        assert len(records)==108
        for subset in (records,[q for q in records if q["seed"]==2041022406 and q["hp"]>=80]):
            xs=[e for q in subset for e in q["detail"]]
            print(len(subset),Counter((v["target"],v["swap"],v["first"]) for v in xs),flush=True)
        panel=[]
        for ref in read(TACT/"complete.json.gz")["refs"]:
            q=read(open_pin(ref))
            if q["assignment"]["enemy"]=="QUEEN_BOSS":
                panel.append(dict(ref=ref,targets=[targets(r,extract(proof,r)) for v in q["pair"] for r in [old_record(v["ref"])]]))
        print(put5(OUT/"targeting.json.gz",dict(replay=records,panel=panel)))
    finally:
        proof.close()


if __name__=="__main__":
    run()
