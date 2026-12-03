"""Checkpoint lineage, critical-path timing and disk accounting."""
import datetime,fnmatch,os,platform
from settings import *
from train import path_for,torch
def stamp(t):
    return datetime.datetime.fromtimestamp(t,datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds")
def logs(pattern,folder):
    matches=list(folder.glob(pattern))
    if not matches:return {}
    a=min(p.stat().st_ctime for p in matches);b=max(p.stat().st_mtime for p in matches)
    return dict(first_create=stamp(a),last_write=stamp(b),span_seconds=max(0,b-a),logs=[p.name for p in matches])
def main():
    historical=read(OLD/"model-index.json");checkpoints={};initial=set()
    curves={a:read(OUT/(a+"-curve.json")) for a in ["B-long","B-XL"]}
    fixed=read(OUT/"sealed.json")
    for a,curve in curves.items():
        for tag in ["8192","16384","32768","best","latest"]:
            path=path_for(a,tag)
            if not path.exists():continue
            state=torch.load(path,map_location="cpu",weights_only=False);step=state["step"]
            expected=min(curve,key=lambda r:r["score"])["step"] if tag=="best" else curve[-1]["step"] if tag=="latest" else int(tag)
            assert step==expected
            initial.add(state["initial"])
            checkpoints[a+"/"+tag]=dict(assets.entry(path),step=step,exposures=step*96,dev_score=state["curves"][-1]["score"])
    assert initial=={historical["checkpoints"]["B-large/8192"]["common_initial"]}
    save(OUT/"model-index.json",dict(base="3ebdd9c",common_initial=next(iter(initial)),architecture=historical["architecture"],
        parameters=historical["parameters"],combat=historical["combat"],outside=historical["outside"],binaries=historical["binaries"],
        parent="experiments/m1-rep-11b/model-index.json",frozen_baseline=historical["checkpoints"]["B-large/8192"],
        retained_c_large=historical["checkpoints"]["C-large/best"],checkpoints=checkpoints,selection_seal=fixed))
    coverage=read(OUT/"data-index.json");audit=read(OUT/"historical-cache-audit.json")
    prior_compact=sum(r["compact"]["size"] for r in zipped(assets.verify(audit["historical_compact"])))
    stages={k:logs(p,REPO.parent) for k,p in dict(collect="rep11c-acquire-*.log",canonical_and_compact="rep11c-encode.log",
        previous_cache_audit="rep11c-audit.log",incremental_index="rep11c-inventory.log",dev_preparation="rep11c-devprep.log",
        b_long="rep11c-train-long.log").items()}
    for k,p in dict(b_xl="train-B-XL.log",development="dev-.log",confirmation="confirm-*.log",milestone="milestone-*.log").items():
        stages[k]=logs(p,LOG)
    confirm=read(OUT/"confirm.json");mile=read(OUT/"milestone.json");clock=read(OUT/"panel-clock.json")
    stages["xl_continuation"]=logs("train-B-XL-continuation.log",LOG)
    # File write spans also capture stages whose workers did not print progress.
    derived={}
    for k,d,pattern in [("trajectory",DATA/"natural","*.gz"),("canonical",CACHE,"*.pkl"),("packed",LOG/"natural-packed-v1","*.pkl"),("inventory",LOG/"inventory","*.json"),("development_preparation",LOG/"development-panels","*.pkl")]:
        with os.scandir(d) as files:
            ts=[e.stat().st_mtime for e in files if fnmatch.fnmatch(e.name,pattern)]
        derived[k]=dict(first=stamp(min(ts)),last=stamp(max(ts)),span_seconds=max(ts)-min(ts),files=len(ts))
    train_seconds={a:sum(r["seconds"] for r in c if a!="B-long" or r["step"]>8192) for a,c in curves.items()}
    def size(folder,pattern):
        with os.scandir(folder) as files:
            return sum(e.stat().st_size for e in files if e.is_file() and fnmatch.fnmatch(e.name,pattern))
    disk=dict(acquisition=coverage["bytes"],historical_packed=prior_compact,
              prep_panels=size(LOG/"development-panels","*.pkl"),index_parts=size(LOG/"inventory","*.json"),
              checkpoints=size(MODELS,"*.pt"),native_confirm=size(DATA/"confirm","*.gz"),native_milestone=size(DATA/"milestone","*.gz"),
              asset_indexes_and_predictions=size(DATA,"*.gz"))
    save(OUT/"compute.json",dict(start=stamp(BEGIN),deadline=stamp(END),archived=stamp(time.time()),elapsed_to_archive_seconds=time.time()-BEGIN,
        platform=platform.platform(),logical_cpus=os.cpu_count(),torch=torch.__version__,device=torch.cuda.get_device_name(),
        gpu_count_used=1,new_natural_workers=12,canonical_and_compact_processes=4,inference_native_workers=12,
        original_budget_minutes=90,extension_ceiling_minutes=30,original_deadline=stamp(ORIGINAL_END),
        training_completion=read(OUT/"training-completion.json"),stage_log_spans=stages,artifact_write_spans=derived,increment_hash_verification=read(OUT/"increment-hash-audit.json"),integration=read(OUT/"integration-check.json"),worker_seconds=dict(natural=coverage["worker_seconds"],confirm=confirm["worker_seconds"],milestone=mile["worker_seconds"]),
        optimization_and_selection_seconds=train_seconds,updates={a:c[-1]["step"] for a,c in curves.items()},
        new_updates={a:c[-1]["step"]-(8192 if a=="B-long" else 0) for a,c in curves.items()},
        training_samples_per_update=96,bytes=disk,panel_clock=clock,execution=read(OUT/"execution.json"),
        infer_worker_seconds={k:v["decisions"]["inference_ns"]/1e9 for k,v in confirm["arms"].items()},
        note="Concurrent stage wall spans overlap and include waiting. execution.xl_end is the exit of the initially launched training process. training_completion.training_finished_epoch includes any authorized continuation. Worker-seconds sum elapsed native shard time. Training excludes the archived 8192 B-long updates. File sizes are logical bytes."))
if __name__=="__main__":main()
