"""Keep a storage-stop receipt and enroll its same frozen incomplete wave again."""
from collections import Counter
from datetime import datetime

from night_portfolio_paths import OUT, read, save


def run():
    current=OUT/"training-production.json"
    old=read(current)
    failures=old["fatal"]
    assert set(failures)=={"pipeline"}
    cause=failures["pipeline"]["error"]
    assert "PermissionError" in cause and "night_portfolio_trials.py" in cause and "mkdir" in cause
    trace=old["waves"]
    partial=trace[-1]
    assert partial.get("accepted",0)==0 and not partial.get("groups")
    assert not partial["artifacts"].get("labels") and not partial.get("entrances")
    prefix=trace[:-1]
    assert old["completed"]==sum(w["accepted"] for w in prefix)
    inventory=sum(read(p)["count"] for p in OUT.glob("training-roster-*.json"))
    tallies=Counter()
    coverage=Counter()
    for w in prefix:
        coverage.update(w["coverage"])
        for s in w["status"].values():
            tallies.update(s["counts"])
    already=sum(w["entrances"] for w in prefix)
    for name,original in (("archive","archive"),("assets","assets"),("campaign","campaign"),
                            ("training-production","training-production")):
        src=OUT/(original+".json")
        dst=OUT/("storage-stop-"+name+".json")
        assert src.exists() and not dst.exists()
        src.rename(dst)
    restored=dict(old,completed=sum(coverage.values()),coverage=coverage,waves=prefix,
                  accepted_status=tallies,attempted_entries=already,pending_entrances=inventory-already,fatal={})
    save(current,restored)
    stop=dict(time=datetime.now().astimezone().isoformat(),completed_roots=old["completed"],
              first_incomplete_wave=partial["number"],partial=partial,failed_write=failures["pipeline"],
              document="The same entry roster and condition keys are retained. Completed trial files are reused.")
    save(OUT/"storage-recovery.json",stop)
    print("recovery point",already,"entries,",old["completed"],"valid roots,",partial["number"],"next wave",flush=True)


if __name__=="__main__":
    run()
