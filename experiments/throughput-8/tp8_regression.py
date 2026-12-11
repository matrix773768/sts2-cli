"""Check unaffected fights and common-root continuation against frozen O96."""
from collections import Counter

from tp8_validate import without_times
from tp8_build import ASSET, ROOT, open_pin, pin, read, save
from tp8_mechanism import receipts


def channels(proof):
    return {name:{r["step"]:r for r in proof[name]} for name in ("conditional_B","conditional_C")}


def engineering():
    folder=ASSET/"experiment-logs/throughput-7.1/fixed-q/tp71-verified.json.gz"
    old={r["id"]:r for r in read(folder)["labels"]}
    accepted=read(ROOT/"dev-o96/tp8-validated.json.gz")["rows"]
    assert len(accepted)==len(old)==144
    for row in accepted:
        assert row["full_proof"]==old[row["id"]]["full_proof"],row["id"]
    baseline=receipts("dev-o96")
    inventory={r["id"]:r for r in accepted}
    findings={}
    for job in ("dev-early-c32","dev-o64"):
        scope=Counter()
        for id,world in receipts(job).items():
            a=baseline[id]["proof"]
            b=world["proof"]
            if (inventory[id]["act"],inventory[id]["tier"])!=(2,"N"):
                assert without_times(a)==without_times(b),(job,id)
                scope["unchanged_out_of_scope"]+=1
                continue
            qs={q["step"]:q for q in a["queries"]}
            left,right=channels(a),channels(b)
            aa={t["step"]:t for t in baseline[id]["search_observation"]}
            bb={t["step"]:t for t in world["search_observation"]}
            for q in b["queries"]:
                step=q["step"]
                early=q.get("tp8_search",{}).get("early_c",False)
                if step not in qs or a["actions"][:step]!=b["actions"][:step]:
                    scope["root_after_physical_fork"]+=1
                    continue
                original=qs[step]
                assert aa[step]["board"]==bb[step]["board"] and aa[step]["mask"]==bb[step]["mask"]
                scope["common_roots"]+=1
                if job=="dev-early-c32" and not early:
                    assert without_times(q)==without_times(original),(id,step)
                    for name in left:
                        assert without_times(left[name].get(step))==without_times(right[name].get(step)),(name,id,step)
                    assert not "tp8_search" in q and a["actions"][step]==b["actions"][step]
                    scope["unchanged_non_trigger"]+=1
                elif early:
                    trace=aa[step]["search"]
                    expected=[t for t in trace["barrier_at"] if t<=32]
                    assert bb[step]["search"]["barrier_at"]==expected
                    assert original["prefixes"][:len(q["prefixes"])]==q["prefixes"]
                    assert not any(t<=32 for t in trace["admitted_at"])
                    scope["early_exact_prefix"]+=1
                if a["actions"][step]!=b["actions"][step]:
                    scope["first_action_divergence"]+=1
        findings[job]=dict(scope)
    save(ROOT/"fixed-engineering.json",dict(historical=pin(folder),o96_complete_equal=144,findings=findings))
    print(findings,flush=True)


if __name__=="__main__":
    engineering()
