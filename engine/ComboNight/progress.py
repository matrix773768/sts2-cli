"""Read only committed shards, checkpoint curves and supervisor receipts when monitoring the night."""
from identity import *
from collections import Counter
def snapshot():
    output={"local":datetime.now().isoformat(timespec="seconds")}
    q=LOG/"queue-quiet";done={p.stem:read(p) for p in q.glob("*.done")}
    output["failed"]={k:v["exit"] for k,v in done.items() if v["exit"]!=0}
    output["finished"]=sorted(done,key=lambda k:done[k]["end"])[-5:]
    fs=list((DATA/"g1-index/train").glob("*.json"))
    output["g1_worlds"]=4*len(fs);output["worlds_last_10min"]=4*sum(f.stat().st_mtime>=time.time()-600 for f in fs)
    curves={}
    for n in ("v1-mid","actor-prefix","v1-auxprefix","v1-main","v1-aux","actor1","v2-main","actor2"):
        p=OUT/(n+"-curve.json")
        if p.exists():
            r=read(p)["rows"][-1];curves[n]=r["step"]
    output["updates"]=curves
    out=read(LOG/"quiet-sensors.json")
    output["gpu"]=(out.get("gpus") or [None])[0];output["ram_free_mb"]=out.get("ram_mb")
    output["sensor_age_s"]=round(time.time()-(LOG/"quiet-sensors.json").stat().st_mtime)
    heartbeat=LOG/"dispatcher-heartbeat"
    if heartbeat.exists():output["dispatcher_age_s"]=round(time.time()-heartbeat.stat().st_mtime)
    for stage in ("iteration-decision","final-seal","final-battle-native","final-runs-metrics"):
        p=OUT/(stage+".json")
        if p.exists():
            r=read(p);output[stage]=r.get("action",r.get("challenger",r.get("source_worlds",r.get("arms",{}).get("A",{}).get("n"))))
    seal=OUT/"final-seal.json"
    if seal.exists():
        settings=read(seal);current={}
        for key in settings["run"]:
            folder=LOG/"final-runs"/key
            current[key]=4*sum(1 for _ in folder.glob("*.receipt.json"))
        output["whole_executions"]=current
        output["single_batches"]={key:sum(1 for _ in (LOG/"final-battle"/key).glob("*.json.gz")) for key in settings["battle"]}
        output["native_batch_audits"]=sum(1 for _ in (LOG/"final-battle-actual").glob("*.json.gz"))
        output["remaining_minutes"]=round((END-time.time())/60,1)
    return output
if __name__=="__main__":print(json.dumps(snapshot(),ensure_ascii=False))
