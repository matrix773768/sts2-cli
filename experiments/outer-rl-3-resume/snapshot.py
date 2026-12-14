"""Small monitoring summary. Include outcomes only for completely frozen panels."""
from resume_job import *
import orjson

def snapshot():
    latest=orjson.loads((JOB/"host.jsonl").read_bytes().splitlines()[-1])
    print(now().isoformat(timespec="seconds"),"remaining",round(left()/60,1),"min",
        "samples",latest["full"],"rate",round(latest.get("full_per_s",0),2),"mem",latest["mem"]["load"],
        "GiB",round(latest["bytes"]/2**30,2),"disk",round(latest["free"]/1e9,2),flush=True)
    for n in latest["active"]:
        p=JOB/f"panels/{n}"
        print(n,len(list(p.glob("*.receipt.json"))),len(read(p/"plan.json")["seeds"]),flush=True)
    if (JOB/"halt.json").exists():
        print("halt",read(JOB/"halt.json"))
    for p in sorted((JOB/"panels").glob("*/result.json"),key=lambda p:p.stat().st_mtime)[-4:]:
        n=p.parent.name
        a=JOB/f"analysis/{n}.json.gz"
        d=read(p)
        line=[n,round(d["wall_s"]),d["status"]]
        if a.exists():
            v=read(a)
            line.append([round(v["means"][k],3) for k in ("act1","reach2","win","changed")])
        print(*line,flush=True)


if __name__=="__main__":
    snapshot()
