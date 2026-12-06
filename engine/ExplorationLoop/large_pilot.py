"""Verify native K16 and recovery before locking the sole formal training arm."""
from time import perf_counter

from large_paths import OUT, RAW, WEIGHTS, cutoff, read, save, sha
from large_play import configure, policy, pool, produce, witness
from large_roster import Roster, quotas
from runtime_audit import identity
import loop1_eval as evaluation
import loop1_fit as learning


def run():
    clock = perf_counter()
    base = identity()
    configure()
    evaluation.OUT, evaluation.RAW = OUT, RAW
    learning.OUT, learning.RAW, learning.WEIGHTS, learning.cutoff = OUT, RAW, WEIGHTS, cutoff
    learning.setup()
    roster = Roster()
    used = set()
    with pool() as work:
        prod, rows, first = produce(work, roster, used, quotas(64), policy("Pilot", 0, base["weight"]),
                                   cutoff("production"))
        assert prod["complete"] and first is not None
        evidence = work.submit(witness, prod["policy"], first).result()
        chosen = {r["id"] for r in prod["selected"]}
        recipe = dict(policy=prod["policy"], selected=prod["selected"], files=prod["files"])
        cache, ref = learning.make_cache(RAW/"features"/"pilot.pt", rows, chosen, recipe)
        historical = learning.development()
        fit = learning.fit("Pilot", 0, cache, ref, base["weight"], False, historical, "pilot",
                           restore_probe=True, diagnostic_roots=64)
        assert fit["probe"]["exact"] and fit["updates"]==8
        panels, subset = evaluation.panel_plan()
        parity = evaluation.evaluate(work, dict(arm="J-B",gen=0,weight=base["weight"],roll=96,frozen_parity=True),
            panels,{k:v[:12] for k,v in subset.items()},"pilot-parity",cutoff("training"))
        assert sum(v["verified"] for v in parity["panels"].values())==24
        learned, next_rows, _ = produce(work, roster, used, quotas(128), policy("Pilot-next", 1, fit["weight"]),
                                      cutoff("production"))
        assert learned["complete"] and all(q["verified"] for q in next_rows)
        assert learned["policy"]["weight"]==fit["weight"]!=base["weight"]
    result = dict(base=base, production=prod, parity=parity, fitting=fit, next=learned, witness=evidence,
                  quality=prod["qualified"], qualified_records=sum(len(q["group"]["labels"]) for q in rows if "group" in q),
                  worlds=sorted(used), elapsed=perf_counter()-clock, archived_prior=sha(OUT/"entrance-audit.json"),
                  passed=True)
    save(OUT/"pilot.json",result)
    print("pilot passed",prod["qualified"],"warm next",learned["qualified"],
          "verified",result["qualified_records"],"wall",round(result["elapsed"],1),flush=True)


if __name__=="__main__":
    run()
