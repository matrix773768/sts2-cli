"""Finish all requested local archives after confirmation. Git publication remains separate."""
from archive import *
import report_search,report_learning,report_night
import re
from math import isclose

def verify_delivery():
    seal=read(OUT/"final-seal.json");single=read(OUT/"final-battle-native.json")
    runs=read(OUT/"final-runs-metrics.json");window=read(OUT/"final-window-actual.json")
    assert single["config_sha"]==sha(OUT/"final-seal.json")
    assert set(single["counts"])==set(seal["battle"]) and len(set(single["counts"].values()))==1
    assert set(runs["arms"])==set(seal["run"]) and window["completed"]>0
    assert all(r["n"]==r["native_tape_replay"]==window["completed"] for r in runs["arms"].values())
    paired=read(LOG/"final-runs-paired-worlds.json.gz")
    first=read(OUT/"protocol.json")["splits"][seal["run_split"]][0]
    assert [world for world,_ in paired]==list(range(first,first+window["completed"]))
    for key,arm in runs["arms"].items():
        rows=[values[key] for _,values in paired]
        for field,total in (("clear","clear"),("reached","boss_reached"),("potions","total_potions"),("elites","total_elites"),("transitions","total_transitions")):
            assert sum(r[field] for r in rows)==arm[total],(key,total)
        assert dict(Counter(r["status"] for r in rows))==arm["statuses"]
    outcomes=read(LOG/"final-battle-outcomes.json.gz");metrics=read(OUT/"final-battle-metrics.json")
    for key,rows in outcomes.items():
        counts=metrics["arms"][key]["all"]["count"]
        assert len(rows)==len({(r[0],r[1]) for r in rows})==single["counts"][key]
        assert sum(r[2] for r in rows)==counts["hp"] and sum(r[3] for r in rows)==counts["wins"]
    key=seal["challenger"]
    baseline={(r[0],r[1]):r for r in outcomes["B"]}
    delta=[(r[2]-baseline[r[0],r[1]][2],r[3]-baseline[r[0],r[1]][3]) for r in outcomes[key]]
    comparison=metrics["pairs"][key+"-B"]["all"]
    assert isclose(sum(h for h,w in delta)/len(delta),comparison["hp"]["mean"],abs_tol=1e-10)
    assert (sum(w>0 for h,w in delta),sum(w<0 for h,w in delta))==(comparison["rescues"],comparison["extra_deaths"])
    inventory=read(OUT/"g1-experience-totals.json")["splits"]
    for split in ("train","dev","hold"):
        counts=inventory[split]["counts"];native=read(OUT/f"g1-{split}-physical.json")["counts"]
        assert (counts["worlds"],counts["fights"])==(native["worlds"],native["settlements"])
    hold=read(OUT/"g1-holdout.json")
    assert hold["final_seal_sha"]==single["config_sha"] and hold["fights"]==inventory["hold"]["counts"]["fights"]
    assert inventory["train"]["counts"]["fights"]>=65536
    result={}
    for name in ("m1-rep-12b-results.md","m1-rep-12b1-results.md","m1-rep-12b-night-results.md"):
        path=REPO/"docs"/name;body=path.read_text(encoding="utf8")
        assert len(body)>950
        for ref in re.findall(r"\]\(([^)]+)\)",body):
            if not ref.startswith(("https://","http://","#")):assert (path.parent/ref).is_file(),(name,ref)
        result[name]=sha(path)
    return result

def finish(closed=False):
    previous=None
    if closed:
        assert read(OUT/"shutdown-proof.json")["host_final"]["tree_drained"]
        previous=read(OUT/"archive-complete.json")
        assert previous["reports"]==verify_delivery()
    else:
        from world_completion import audit as check_world_completion
        check_world_completion()
        for gen in ("g1","g2"):
            if (OUT/(gen+"-producer.json")).exists():experience(gen)
        watcher=LOG/"queue-quiet/q-formal-output-watch.json"
        if watcher.exists():
            until=min(time.time()+55,END-60)
            while not watcher.with_suffix(".done").exists() and time.time()<until:time.sleep(1)
    files();compute()
    if not closed:
        report_search.report()
        report_learning.report()
    report_night.generate()
    reports=verify_delivery()
    write(OUT/"archive-complete.json",dict(epoch=time.time(),base=read(OUT/"protocol.json")["base"],seal=sha(OUT/"final-seal.json"),
        reports=reports,single=sha(OUT/"final-battle-native.json"),whole=sha(OUT/"final-runs-metrics.json"),
        validated_before_drain=previous["epoch"] if previous else None,shutdown=sha(OUT/"shutdown-proof.json") if closed else None))
    print("research reports and archives complete",flush=True)

if __name__=="__main__":
    if sys.argv[1:]==["closed"]:
        from quiet_mode import envelope
        if time.time()>=END:raise TimeoutError("night closed")
        with envelope("quiet-envelope-closeout"):finish(True)
    else:finish()
