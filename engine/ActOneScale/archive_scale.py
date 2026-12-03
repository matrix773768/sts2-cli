"""Seal reproducibility metadata and reconcile measured compute and all attempted worlds."""
from datetime import datetime, timezone, timedelta
import os
import platform
import time
import torch
from scale import ARMS, OLD, OUT, REPO, assets, read, save
from train_scale import checkpoint_path, model_from

def stamp(t):
    return datetime.fromtimestamp(t,timezone(timedelta(hours=8))).isoformat(timespec="seconds")

def main():
    archive=read(OLD/"model-index.json")
    inherited={k:v for k,v in archive["checkpoints"].items()}
    for v in inherited.values():
        assets.verify(v)
    models={}
    initial=set()
    for arm in ARMS:
        curve=read(OUT/(arm+"-curve.json"))
        assert [r["step"] for r in curve]==list(range(256,8193,256))
        best=min(curve,key=lambda row:row["score"])
        for tag in ("2048","4096","8192","best","latest"):
            p=checkpoint_path(arm,tag)
            state=torch.load(p,map_location="cpu",weights_only=False)
            assert state["step"]==(best["step"] if tag=="best" else 8192 if tag=="latest" else int(tag))
            initial.add(state["initial"])
            models[arm+"/"+tag]=dict(assets.entry(p),step=state["step"],common_initial=state["initial"],
                                      samples=state["step"]*96,dev_score=state["curves"][-1]["score"])
    assert len(initial)==1
    original=model_from(assets.verify(inherited["C/latest"]),"cpu").state_dict()
    repeat=model_from(checkpoint_path("C-small-long","2048"),"cpu").state_dict()
    gap=max((original[k]-repeat[k]).abs().max().item() for k in original)
    save(OUT/"model-index.json",dict(base="5b0e670",architecture=archive["architecture"],parameters=archive["parameters"],
         combat=archive["combat"],outside=archive["outside"],binaries={k:archive["binaries"][k] for k in ("rep11a","rep11a_live4")},
         historical=inherited,checkpoints=models,small_2048_vs_archived_max_parameter_abs=gap))
    coverage=read(OUT/"data-index.json")
    times={}
    paths={"collection":"rep11b-natural-*.log","encoding":"rep11b-encode.log","small_training":"rep11b-train-small.log",
           "large_training":"rep11b-train-large.log","confirmation":"rep11b-confirm-*.log","fixed_update_panel":"rep11b-milestone-*.log",
           "offline_diagnostics":"rep11b-diagnose.log","index":"rep11b-data.log",
           "smoke_initial":"rep11b-diagnostic-smoke.log","smoke_contiguous":"rep11b-diagnostic-smoke2.log"}
    for name,pattern in paths.items():
        matches=list(REPO.parent.glob(pattern))
        if matches:
            start=min(p.stat().st_ctime for p in matches)
            end=max(p.stat().st_mtime for p in matches)
            times[name]=dict(start=stamp(start),last_log_write=stamp(end),span_s=max(0,end-start),logs=[p.name for p in sorted(matches)])
    curves={a:read(OUT/(a+"-curve.json")) for a in ARMS}
    seconds={a:sum(r["seconds"] for r in v) for a,v in curves.items()}
    infer={k:v["decisions"]["inference_ns"]/1e9 for k,v in read(OUT/"confirm.json")["arms"].items()}
    save(OUT/"compute.json",dict(platform=platform.platform(),logical_cpus=os.cpu_count(),torch=torch.__version__,
        cuda=torch.cuda.get_device_name(),measured=times,train_and_selection_seconds=seconds,train_updates={a:8192 for a in ARMS},
        budget_minutes=90,first_timestamp="2026-12-03T13:05:34+08:00",elapsed_to_archive_s=time.time()-1796274334,
        confirmation_workers=12,increment_collectors=12,cache_processes=3,milestone_workers=12,training_device_count=1,
        samples_per_arm=8192*96,samples_per_joint_source=8192*48,reused_natural=16384,reused_cache_shards=1024,
        increment_natural=49152,increment_cf_branches=sum(v for k,v in coverage["increment"]["counts"].items() if k.endswith("/branches")),
        smoke_note="The initial stride-of-three feature-shard smoke subset contained no development CF menus. A contiguous 120-shard smoke subset validated the diagnostic; neither smoke selected weights or changed formal panels.",
        new_cache_shards=3072,native_confirmation_runs=8192*5,matched_update_development_runs=1024*10,
        confirm_inference_worker_seconds=infer,prepared=stamp(time.time()),
        note="Wall-clock spans include waits when a process was launched before its inputs were ready. Concurrent phases overlap. Training seconds sum timed optimization/selection blocks. Inference seconds sum native-worker roundtrip durations."))
if __name__=="__main__": main()
