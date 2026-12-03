"""Run the frozen confirmation to its reserved sample counts after the overnight window."""
import math
from contextlib import ExitStack
from unittest.mock import patch

import confirm
import full_replication
import panels
from final_contract import apply_reservation
from night_inputs import CFG, EXE, INDEX, LOG, MODEL, OUT, OUTSIDE, assets, read, save, time


def main():
    apply_reservation()
    seal = read(LOG / "sealed.json")
    end = read(LOG / "training-end.json")
    assert (seal["update"], seal["weights"], seal["bests"]) == (end["u"], end["weights"], end["bests"])
    best = read(MODEL / "full-best/index.json")
    assert (best["update"], best["weights"]) == (end["bests"]["full"]["u"], end["bests"]["full"]["weights"])
    refs = {"latest8213": INDEX["initial"]["weights"], "9c1-best": INDEX["best"]["files"]["weights"],
            "selected-full-best": best["files"]["capacity.bin"], "10a-latest": seal["export"]}
    design = read(OUT / "full-replication.json")
    assert list(refs) == design["models"] and design["waves"] * design["per_wave"] == 12288
    lock = dict(candidates={k: assets.entry(assets.verify(v)) for k,v in refs.items()},
                latest_checkpoint=assets.entry(assets.verify(seal["latest"])), best_update=best["update"], latest_update=seal["update"],
                donor=CFG["confirmation_donors"], primary=CFG["confirmation_full"], replication=design["worlds"],
                design=assets.entry(EXE), outside=assets.entry(OUTSIDE / "capacity.bin"),
                replication_contract_sha256=assets.sha(OUT / "full-replication.json"))
    path = LOG / "makeup-lock.json"
    if path.exists():
        assert read(path)["lock"] == lock
    else:
        save(path, dict(started=time.time(), lock=lock))

    # Only the three evaluation modules consult the old night deadline here.
    # Keep the frozen training sources, checkpoint, seed ranges and trial budgets intact.
    with ExitStack() as ctx:
        for module in (confirm, panels, full_replication):
            ctx.enter_context(patch.object(module, "deadline", return_value=math.inf))
        confirm.main()
    result = read(LOG / "full-replication/result.json")
    assert set(result["policies"]) == set(refs)
    assert all(r["n"] == 12288 for r in result["policies"].values())
    assert assets.entry(assets.verify(seal["latest"])) == lock["latest_checkpoint"]
    save(LOG / "makeup-complete.json", dict(finished=time.time(), lock=assets.entry(path),
         primary_per_model=1024, replication_per_model=12288))


if __name__ == "__main__":
    main()
