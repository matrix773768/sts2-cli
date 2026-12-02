"""Reconcile both training segments and all recorded development points."""
from collections import Counter,defaultdict
from datetime import datetime
import re
import math
import json
import numpy as np
from confirm import NIGHT, WORK, RESULT, archive, read, save, assets, read_checkpoint, REPO, groups_for

LOG=assets.resolve("experiment-logs/rep7b1-night-01")
def ledger(name):
    return [json.loads(l) for l in (LOG/name).read_text(encoding="utf-8-sig").splitlines()]

def main():
    result=read(NIGHT/"completion.json")
    resume=read(REPO/"experiments/m1-rep-8a/resume.json")
    frozen=read(REPO/"experiments/m1-rep-8a/frozen.json")
    begin=read_checkpoint(NIGHT/"start.pt")
    final=read_checkpoint(assets.verify(result["latest"]))
    start,end=begin["ppo_steps"],final["ppo_steps"]
    split=frozen["step"]
    assert (start,split,end)==(36,169,result["end"]) and result["start"]==split
    assert final["state"]["weights"]==assets.sha(NIGHT/"capacity.bin")
    assert final["state"]["night_index"]==frozen["night_index"]
    assert final["state"]["rep7b_course"]==begin["state"]["rep7b_course"]
    stdout=[]
    for file in ("train.stdout.log","train.rep8a-resume.stdout.log"):
        stdout.extend((int(u),float(w),float(p)) for u,w,p in
                      (l.split() for l in (LOG/file).read_text().splitlines() if l.strip()))
    assert [u for u,w,p in stdout]==list(range(start+1,end+1))
    assert not (LOG/"train.rep8a-resume.stderr.log").stat().st_size
    previous=begin["state"]["weights"]
    updates=[];exposures=Counter();last={};times={}
    for path,(u,wall,parity) in zip(sorted(NIGHT.glob("update-*.json")),stdout,strict=True):
        r=read(path);p=r["ppo"]
        assert r["update"]==u and r["generation"]==previous and r["weights"]!=previous
        assert p["parity"]==parity and abs(r["wall"]-wall)<.00501
        assert p["epochs"]==2 and p["steps"]==12 and r["effective"]==4096
        assert p["parity"]<4e-5 and all(math.isfinite(x) for x in p["metrics"].values())
        assert sum(r["strata"].values())==r["episodes"]
        previous=r["weights"];times[u]=path.stat().st_mtime
        for k,v in r["strata"].items():
            exposures[k]+=v;last[k]=u
        r["saved_at_unix"]=times[u]
        updates.append(r)
    assert previous==final["state"]["weights"] and updates[split-start-1]["weights"]==frozen["weights"]["sha256"]
    assert resume["first_two"][0]["weights"]==updates[split-start]["weights"]
    assert resume["first_two"][1]["weights"]==updates[split-start+1]["weights"]
    plan=final["state"]["rep7b_pacing"];assert plan["completed"]==end-start
    groups=groups_for(final["state"],final_bank=True)
    stock=read(NIGHT/"contract.json")["stock"];strata={}
    for k,encs in groups.items():
        ids={r["id"] for rows in encs.values() for r in rows}
        took=sum(final["state"]["exposures"].get(i,0)-begin["state"]["exposures"].get(i,0) for i in ids)
        used=[final["state"]["exposures"].get(i,0) for i in ids]
        assert took==exposures[k] and max(used)<=64
        assert sum(64-v for v in used)==stock[k]["remaining"]-took
        strata[k]=dict(episodes=took,roots=len(ids),capped=sum(v==64 for v in used),
                       remaining=stock[k]["remaining"]-took,last_update=last[k],paced=k in plan["limited"])
    assert all(plan["spent"][k]==exposures[k] for k in plan["limited"])
    anchors={start:begin["state"]["run_elapsed"],split:frozen["elapsed"],end:final["state"]["run_elapsed"]}
    for path in [*NIGHT.glob("milestone-*.pt"),*[assets.verify(b) for b in result["best"].values()]]:
        cp=read_checkpoint(path);anchors[cp["ppo_steps"]]=cp["state"]["run_elapsed"]
    times[start]=(NIGHT/f"dev-{start:06}.json").stat().st_mtime
    launch=json.loads((LOG/"rep8a-resume-launch.json").read_text(encoding="utf-8-sig"))
    restart=datetime.fromisoformat(re.sub(r"(\.\d{6})\d+",r"\1",launch["start"])).timestamp()
    clock={}
    for lo,hi in zip(sorted(anchors),sorted(anchors)[1:]):
        a=restart if lo==split else times[lo]
        b=times[hi]
        for u in range(lo+1,hi):
            clock[u]=anchors[lo]+(anchors[hi]-anchors[lo])*(times[u]-a)/(b-a)
    clock.update(anchors)
    assert all(clock[u]<clock[u+1] for u in range(start,end))
    curves=[];raw=[]
    for path in sorted(NIGHT.glob("dev-*.json")):
        p=read(path);u=p["update"];raw.append(p)
        m=p["metrics"];o=m["observed"];s=m["search"]
        curves.append(dict(update=u,decisions=(u-start)*4096,elapsed_s=round(clock[u],3),clock_source="checkpoint" if u in anchors else "anchored_save_time",
            wins=p["wins"],fights=p["fights"],hp=p["mean_hp"],score=p["score"],
            single={k:v.get("mae") for k,v in o["tasks"].items() if k!="kill"},
            multi={k:v.get("multistep_witness_exact",{}).get("mae") for k,v in s["tasks"].items() if k!="potential_kill"},
            lower={k:v.get("lower",{}).get("multistep_violation") for k,v in s["tasks"].items()},
            kill=o["tasks"]["kill"],potential_kill=s["tasks"]["potential_kill"],practice_kill=m["practice"]["tasks"]["kill"],
            readout={k:dict(centered=v["centered_score"],flips=v["greedy_readout_flips"],n=v["roots"],
                            fraction=v["greedy_readout_flips"]/v["roots"]) for k,v in m.items()}))
    assert [r["update"] for r in curves]==[start,*range(64,end,64),end]
    assert max(curves,key=lambda r:(r["wins"],r["hp"]))["update"]==result["best"]["combat"]["update"]
    assert min(curves,key=lambda r:r["score"])["update"]==result["best"]["mechanism"]["update"]
    for r in updates:r["elapsed_s"]=clock[r["update"]]
    hw=[r for r in ledger("hardware-compact.jsonl") if "gpu" in r and "cpu" in r and not r.get("error")]
    hours=[]
    for h in range(8):
        lo=h*3600.;hi=(h+1)*3600. if h<7 else result["wall"]
        part=[r for r in updates if lo<r["elapsed_s"]<=hi]
        samples=[r for r in hw if lo<clock.get(r.get("update"),-1)<=hi]
        def vals(get):return [float(v) for r in samples if (v:=get(r)) not in (None,"N/A","[N/A]")]
        def med(get):
            vs=vals(get);return float(np.median(vs)) if vs else None
        hrs=dict(hour=h+1,updates=len(part),dec_s=sum(r["effective"] for r in part)/(hi-lo),samples=len(samples),
                 exposures=dict(sum((Counter(r["strata"]) for r in part),Counter())))
        for dest,key in (("gpu_mhz","clocks.gr"),("gpu_c","temperature.gpu"),("gpu_w","power.draw"),("limit_w","enforced.power.limit"),
                         ("gpu_pct","utilization.gpu"),("vram_mib","memory.used")):
            hrs[dest]=med(lambda r:r["gpu"].get(key))
        for dest,key in (("cpu_mhz","ProcessorFrequency"),("cpu_pct","PercentProcessorTime")):
            hrs[dest]=med(lambda r:r["cpu"].get(key))
        hrs["zone_c"]=med(lambda r:r["cpu_zone_K"]-273.15 if r.get("cpu_zone_K") else None)
        hrs["disk_queue"]=med(lambda r:r["disk"]["AvgDiskQueueLength"])
        hrs["thermal_samples"]=sum(r["gpu"]["clocks_event_reasons.sw_thermal_slowdown"]=="Active" for r in samples)
        hrs["powercap_samples"]=sum(r["gpu"]["clocks_event_reasons.sw_power_cap"]=="Active" for r in samples)
        hours.append(hrs)
    WORK.mkdir(exist_ok=True,parents=True)
    audit=dict(start=start,pause=split,end=end,elapsed=result["wall"],checkpoint_elapsed=anchors[end],
        updates=end-start,decisions=sum(r["effective"] for r in updates),executed=sum(r["executed"] for r in updates),
        fights=sum(exposures.values()),parity_max=max(r["ppo"]["parity"] for r in updates),
        parity_median=float(np.median([r["ppo"]["parity"] for r in updates])),
        throughput=(end-start)*4096/result["wall"],strata=strata,hours=hours,
        hardware=dict(samples=len(hw),ac=dict(Counter(r["ac"] for r in hw)),overlays=dict(Counter(r["overlay"] for r in hw)),
                      cpu_flags=dict(Counter(str(r["cpu"]["PerformanceLimitFlags"]) for r in hw)),
                      hw_thermal=sum(r["gpu"]["clocks_event_reasons.hw_thermal_slowdown"]=="Active" for r in hw)),
        archival=dict(updates=archive(WORK/"updates.json.gz",updates),development=archive(WORK/"development.json.gz",raw),
                      completion=assets.entry(NIGHT/"completion.json"),hardware=assets.entry(LOG/"hardware-compact.jsonl"),
                      stdout=[assets.entry(LOG/n) for n in ("train.stdout.log","train.rep8a-resume.stdout.log")]),
        checkpoints=result,anchors=anchors)
    (RESULT).mkdir(exist_ok=True)
    (RESULT/"audit.json").write_text(json.dumps(audit,indent=2)+"\n")
    (RESULT/"curve.json").write_text(json.dumps(curves,separators=(",",":"))+"\n")
    print(end,audit["decisions"],audit["fights"],audit["throughput"],len(curves),len(hw))
if __name__=="__main__":main()
