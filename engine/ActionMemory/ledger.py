"""Account for formal, accepted, superseded and isolated benchmark work separately."""
import gzip
import hashlib
import json
from pathlib import Path
import time
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
WORK=HERE.parents[2]/"rep6-work"
OUT=REPO/"experiments/m1-rep-6"
def read(path):return json.loads(path.read_bytes())
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    checkpoints=read(OUT/"checkpoints.json");arms=tuple(checkpoints["arm"]);restore={}
    for arm in arms:
        d=WORK/"restore-final"/arm
        runs=[read(p) for p in d.glob("invocation-*.json")]
        assert len(runs)==1 and runs[0]["exit_code"]==0 and not list(d.glob("update-*.json"))
        sha=digest(d/"latest.pt");assert sha==checkpoints["arm"][arm]["latest"]["sha256"]
        restore[arm]=dict(checkpoint=sha,command=runs[0],updates_executed=0)
    def costs(folder):
        result={}
        for a in arms:
            rows=[read(p) for p in sorted((folder/a).glob("update-*.json"))]
            result[a]=dict(effective=sum(r["effective"] for r in rows),executed=sum(r["executed"] for r in rows),
                replayed_prefix=sum(r["prefix_steps"] for r in rows),complete_updates=len(rows),
                complete_update_s=sum(r["wall_s"] for r in rows),checkpoint=digest(folder/a/"latest.pt"))
        return result
    accepted=costs(WORK/"accepted");replaced=costs(WORK/"engineering")
    survey=read(OUT/"survey.json")
    trial_count={}
    for arm in ("R0","R3"):
        cases=[r for r in survey["trials"] if r["arm"]==arm]
        assert all("error" not in r and r["ppo"]["epochs"]==2 for r in cases)
        base=sum(r["n"] for r in cases)
        overlap=sum(r.get("overlap",{}).get("produced",0) for r in cases)
        pipelines=read(OUT/("pipeline-"+arm+".json"))+read(OUT/("joint-"+arm+".json"))
        full=sum(r.get("n",4096) for r in pipelines)
        repetitions=sum(len(read(OUT/(t+arm+".json"))[key]) for t,key in (("partition-","learner"),("resident-","results")))
        trial_count[arm]=dict(main_sweep=base,overlap=overlap,pipeline_and_joint=full,two_fixed_rollouts=8192,
             isolated_ppo_input_decisions=base+overlap+full+4096*repetitions,
             collected_effective_including_repeated_frozen_runs=base+overlap+full+8192,
             main_sweep_executed=sum(r["raw"] for r in cases),main_sweep_prefix=sum(r["prefix_steps"] for r in cases))
    device=read(OUT/"four-arm-device.json")
    final=read(OUT/"survey-completion.json")
    data=dict(origin=dict(checkpoint=checkpoints["parent"],ppo_history=13451264),formal=dict(seconds=0,updates=0),
        accepted=accepted,superseded=replaced,negative_control=dict(first_max_delta=1.4901161193847656e-8,
            reason="parallel floating point accumulation in CUDA index_add changed low bits; ordered segment reduction passed from common start"),
        restore=restore,survey=dict(first_stage_seconds=survey["elapsed_s"],heavy_measurements_seconds=final["elapsed_s"],
            discarded_ppo=trial_count,component_timing_only={k:dict(n=v["n"],epochs=v["epochs"]) for k,v in device.items()},
            timing_scope="Also ran no-Adam forward/backward probes and repeated frozen inference. PPO counts here include repeated replay of the same frozen sample."),
        diagnose=dict(historical_roots=654,models=4,manual_natural_roots=2,manual_fixture=1,manual_single_states_per_model=37,
            frozen_new_runs_per_model=[256,128],calibration_worlds_per_model=64))
    (OUT/"cost.json").write_text(json.dumps(data,indent=2),encoding="utf8")
if __name__=="__main__":main()
