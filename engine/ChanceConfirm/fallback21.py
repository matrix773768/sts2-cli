"""Reproduce an unsupported public clone and test the isolated fail-closed repair."""
from collections import Counter
from time import perf_counter

from paths21 import OUT,RAW,open_pin,pin,read,save
from native21 import Session

SEED=4021910781


def main():
    before=perf_counter()
    source=read(OUT/"single-sources.json.gz")
    old=next(f for f in source["failed"] if f["seed"]==SEED)
    baseline=Session("1")
    candidate=Session("3")
    outputs=[]
    try:
        try:
            baseline.world(SEED,"JBK2")
        except RuntimeError:
            baseline.bridge.err.flush()
            original=(baseline.bridge.work/"stderr").read_text(errors="replace")
        else:
            raise AssertionError("Expected the archived public clone failure")
        assert "live sample public board" in original
        w,repaired=candidate.world(SEED,"JBK2")
        assert repaired["verified"],repaired.get("failure")
        denied=[]
        for q in repaired["b_receipts"]:
            bad=[x for x in q["samples"] if x.get("failure")=="ConditionalPublicMismatch"]
            if bad:
                assert q["quote"] is None and not q["applied"]
                assert all(not x["verified"] for x in bad)
                assert w["tape"][q["step"]]==q["actor"]
                denied.append(dict(step=q["step"],keys=[x["key"] for x in bad],
                                   public_differences=[d for x in bad for d in x["rejected_public_fields"]]))
        assert denied
        pilot=read(OUT/"pilot-r2-battle.json")
        for ref in pilot["files"]:
            data=read(open_pin(ref))
            for arm in ("B","once","C"):
                old_r=data["arms"][arm]
                r=candidate.battle(data["entry"]["job"],arm)
                assert r["verified"],r.get("failure")
                match=("hp","win","actions","c_overrides","b_overrides","proof")
                assert all(r[k]==old_r[k] for k in match),(data["entry"]["key"],arm)
                assert all(a["estimates"]==b["estimates"] for a,b in zip(
                    r["c_receipts"],old_r["c_receipts"],strict=True))
                outputs.append(dict(root=data["entry"]["key"],arm=arm,physical=r["proof"],
                                   c=r["c_overrides"],b=r["b_overrides"]))
        path=RAW/"fallback"/f"{SEED}.json.gz"
        save(path,dict(source=old["file"],raw_native_failure=original,deny=denied,replay=repaired,
                       parity=outputs))
        save(OUT/"fallback-engineering.json",dict(file=pin(path),seed=SEED,status=repaired["status"],
              verified=repaired["verified"],fallback_roots=len(denied),normal_parity=len(outputs),
              fields=Counter(n for r in denied for n in r["public_differences"]),formal_build_unchanged=True,
              wall_s=perf_counter()-before))
    finally:
        baseline.close()
        candidate.close()


if __name__=="__main__":
    main()
