"""Read an atomic snapshot and validate the post-pause generation and pacing chain."""
import io
import json
import math
import torch
from freeze import RESULT, assets, directory, digest

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def main():
    frozen=read(RESULT/"frozen.json")
    run=directory("rep7b1-night-01")
    logs=assets.resolve("experiment-logs/rep7b1-night-01")
    launch=read(logs/"rep8a-resume-launch.json")
    processes=read(logs/"rep8a-resume-processes.json")
    assert processes["trainer"]==launch["trainer"] and processes["training_groups"]==1
    assert len(set(processes["workers"]))==8 and processes["monitor"]==launch["monitor"]
    assert (logs/"train.rep8a-resume.stderr.log").stat().st_size==0
    assert (logs/"monitor.rep8a.stderr.log").stat().st_size==0
    snapshot=torch.load(io.BytesIO((run/"latest.pt").read_bytes()),map_location="cpu",weights_only=False)
    parent=torch.load(assets.verify(frozen["checkpoint"]),map_location="cpu",weights_only=False)
    state=snapshot["state"]
    step=snapshot["ppo_steps"]
    assert step>=frozen["step"]+2 and snapshot["rep7b"]==parent["rep7b"]
    assert state["night_index"]==frozen["night_index"] and state["rep7b_implementation"]==frozen["implementation"]
    assert digest(state["rep7b_course"])==frozen["curriculum"]["rep7b_course"]
    p=state["rep7b_pacing"]
    old=parent["state"]["rep7b_pacing"]
    assert all(p[k]==old[k] for k in p if k not in ("completed","spent"))
    assert p["seconds"]==launch["seconds"]==28800
    assert p["completed"]-old["completed"]==step-frozen["step"]
    assert all(old["spent"][k]<=v<=p["limited"][k] for k,v in p["spent"].items())
    counts=state["exposures"]
    assert max(counts.values())<=64
    assert all(counts.get(k,0)>=v for k,v in parent["state"]["exposures"].items())
    previous=frozen["weights"]["sha256"]
    generations=[]
    for i in range(frozen["step"]+1,step+1):
        path=run/f"update-{i:06}.json"
        r=read(path) if path.exists() else state["last_update"]
        assert r["update"]==i and r["generation"]==previous and previous!=r["weights"]
        ppo=r["ppo"]
        assert r["effective"]==4096 and ppo["epochs"]==2 and ppo["steps"]==12
        assert math.isfinite(ppo["parity"]) and ppo["parity"]<4e-5
        assert all(math.isfinite(x) for x in ppo["metrics"].values())
        generations.append(dict(update=i,weights=r["weights"],parity=ppo["parity"],effective=r["effective"],
                                adam_steps=ppo["steps"],epochs=ppo["epochs"],kl=ppo["metrics"]["kl"]))
        previous=r["weights"]
    assert state["weights"]==previous
    assert frozen["elapsed"]<state["run_elapsed"]<28800
    records=[json.loads(x) for x in (logs/"hardware-compact.jsonl").read_text(encoding="utf-8-sig").splitlines()]
    samples=[r for r in records if r.get("trainer")==launch["trainer"] and r.get("update",0)>frozen["step"]]
    sample=samples[-1]
    assert all(sample.get(k) is not None for k in ("gpu","cpu","disk","available_MiB","top_processes"))
    assert "error" not in sample
    info=dict(run=run.name,start=launch["start"],paused_update=frozen["step"],observed_update=step,
              elapsed=state["run_elapsed"],remaining=28800-state["run_elapsed"],horizon=28800,
              first_two=generations[:2],generations_checked=len(generations),max_parity=max(r["parity"] for r in generations),
              last_weights=previous,max_root_exposure=max(counts.values()),pace_completed=p["completed"],
              process_check=processes,hardware_interval_s=120,
              sample=dict(time=sample["time"],update=sample["update"],ac=sample["ac"],gpu=sample["gpu"],cpu=sample["cpu"]),
              sample_log="experiment-logs/rep7b1-night-01/hardware-compact.jsonl",
              stdout="experiment-logs/rep7b1-night-01/train.rep8a-resume.stdout.log",
              resume_command="engine/TacticalNight/night.py rep7b1-night-01 --resume --seconds 28800")
    (RESULT/"resume.json").write_text(json.dumps(info,indent=2)+"\n",encoding="utf8")
    print(json.dumps({k:info[k] for k in ("observed_update","elapsed","remaining","max_parity","max_root_exposure","generations_checked")}))
if __name__=="__main__":main()
