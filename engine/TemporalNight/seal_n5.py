"""Preserve a completed N5 learner at a development-supported allocation boundary."""
from collections import Counter
from time import time

from act_train import DATA, DEV, ROLLOUTS, latest
from night_paths import RAW, read, save, seal, sha


def finish():
    assert not (DEV/"end.json").exists()
    ledger=read(DEV/"learning.json")
    tests=[(int(k),row["vs_initial"]) for k,row in ledger["points"].items() if k!="0"]
    tests.sort()
    assert len(tests)>=4 and all(delta["ci95"][1]<0 for _,delta in tests[-4:])
    assert ledger["best"]==0
    newest=latest()
    assert newest["generation"]>=tests[-1][0]
    original_b=read(DEV/"backend.json")
    assert original_b["winner"]=="B"
    attempted=[]
    for p in sorted(DATA.glob("train-*")):
        gen=int(p.name.split("-")[-1])
        if gen<=newest["generation"]:
            continue
        shards=[f for f in p.glob("*.json.gz") if not f.name.endswith(".repair.json.gz")]
        cases=[r for f in shards for r in read(f)["rows"]]
        c=Counter(r["status"] for r in cases)
        attempted.append(dict(generation=gen,allocated=ROLLOUTS,records=len(cases),status=dict(c),
                              files=[dict(path=f.relative_to(RAW).as_posix(),sha256=sha(f)) for f in shards]))
    decision=dict(rule="stop allocating N5 after four completed negative paired developer checks; advance N6",
                  paired_checks={str(n):v for n,v in tests},selected_baseline=0,durable_generation=newest["generation"],
                  uncommitted_rollouts=attempted,stage_wall_before_handoff=time()-read(DEV/"clock.json")["start"])
    seal(DEV/"stage-stop-decision.json",decision)
    ledger["last"]=newest["generation"]
    save(DEV/"learning.json",ledger)
    save(DEV/"end.json",dict(backend=original_b["winner"],best=read(DEV/"points/000.json"),latest=newest,
                             evaluations=sorted(map(int,ledger["points"])),finish=time(),early_stop=decision["rule"]))
    print("N5 sealed after", newest["generation"], "durable generations. N6 can start.",flush=True)


if __name__=="__main__":
    finish()
