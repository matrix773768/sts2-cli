"""Summarize actual generation, optimizer and save costs without extrapolating search labels."""
import argparse
import json
import statistics
from collections import Counter
from contract import OUT,assets

def aggregate(name):
    folder=assets.resolve("checkpoints/"+name);rows=[json.loads(p.read_bytes()) for p in sorted(folder.glob("update-*.json"))]
    duration=sum(x["wall"] for x in rows)
    completed=json.loads((folder/"completion.json").read_bytes())
    total=completed["wall"]
    episodes=sum(r["episodes"] for r in rows)
    effective=sum(r["effective"] for r in rows);strata=Counter();statuses=Counter();known=[0]*7
    for r in rows:
        strata.update(r["strata"]);statuses.update(r["observed_status"])
        known=[a+b for a,b in zip(known,r["observed_known"])]
    return dict(updates=len(rows),effective=effective,executed=sum(r["executed"] for r in rows),episodes=episodes,
                update_wall=duration,invocation_wall=total,mean_worker_s=statistics.mean(r["worker"] for r in rows),
                mean_collect_s=statistics.mean(r["collection"] for r in rows),mean_learn_s=statistics.mean(r["learn"] for r in rows),
                seconds_per_update=duration/len(rows),episodes_per_s=episodes/duration,
                steady_decisions_per_s=effective/duration,invocation_decisions_per_s=effective/total,
                max_parity=max(r["ppo"]["parity"] for r in rows),strata=strata,statuses=statuses,online_known=known,
                first_gradient=rows[0]["gradient"],source=assets.entry(folder/"completion.json"))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("run");p.add_argument("--reference");a=p.parse_args()
    main=aggregate(a.run);bench=aggregate(a.reference) if a.reference else main
    data=dict(acceptance=main,reference=bench,episodes_per_s=bench["episodes_per_s"],seconds_per_update=bench["seconds_per_update"])
    (OUT/"pilot.json").write_text(json.dumps(data,indent=2))
