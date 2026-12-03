"""Finalize asset identities, screen-to-transition joins, model metadata and compute ledger."""
import collections, json, os, platform, time
from datetime import datetime,timezone,timedelta
from pathlib import Path
import sys
from produce import DATA, LOG, OUT, MODELS, W, PIN, OUTSIDE, EXE11, REPO, assets, read, save, zipped
def screen_index():
    files=[];total=0
    source=read(OUT/"data-index.json")
    for x in source["shards"]:
        raw=zipped(assets.verify({k:x[k] for k in ("path","size","sha256")}))
        p=DATA/"screens"/f"{raw['start']}.json.gz"
        extra=zipped(p);baselines=[r for r in raw["rows"] if r["fork"] is None]
        for a,b in zip(baselines,extra["rows"],strict=True):
            for k in ("world","status","hash","steps","end","split"):
                assert a[k]==b[k],(k,a["world"])
            table=b["screen_table"]
            for r,(step,action,pre,post) in zip(a["rows"],b["screen_pairs"],strict=True):
                assert (step,action)==(r["step"],r["action"])
                z=table[pre];assert z["phase"]==r["pre"]["phase"] and table[post]["phase"]==r["post"]["phase"]
                legal={i:m for i,m,target in z["legal"]}
                assert legal=={i:m for i,m in enumerate(r["menu"]) if i!=r["mask"]} and action in legal
                total+=1
        files.append(assets.entry(p)|dict(first=extra["start"],worlds=extra["n"],worker_seconds_before_archive=extra["seconds"]))
    assert total==source["decisions"]
    save(OUT/"screen-index.json",dict(join=["world","step"],worlds=source["worlds"],matched_outside_steps=total,files=files))
def meta():
    import torch
    assert assets.verify(PIN)==W/"capacity.bin"
    outside=assets.entry(OUTSIDE/"capacity.bin")
    checkpoints={};curves=read(OUT/"training-curves.json")
    for arm in "BC":
        for tag in ["best","latest"]:
            path=MODELS/(arm+"-"+tag+".pt")
            info=torch.load(path,map_location="cpu",weights_only=False)
            checkpoints[arm+"/"+tag]=assets.entry(path)|dict(step=info["step"],samples=info["samples"],score=info["selection"])
            if tag=="best":assert info["step"]==min((r for r in curves if r["arm"]==arm),key=lambda r:r["score"])["step"]
    index=dict(base="c56fa3e",architecture="entity-boss-node-dag-24-v1",parameters=120457,combat=PIN,
            outside=outside,checkpoints=checkpoints,binaries={name:assets.entry(EXE11.with_name(name+".exe")) for name in ("rep11a","rep11a_live3","rep11a_live4","rep11a_screens")})
    index["frozen_metadata"]=[assets.entry(W/"capacity.json"),assets.entry(OUTSIDE/"capacity.json")]
    index["training"]={"model_family":"Value", "width":24,"optimizer":"AdamW","batch_size":96,"steps":2048,
                       "fields":["model","optimizer","torch_rng","rng","step","arm","samples","selection"]}
    index["materialized_collectors"]={k:assets.entry(EXE11.parents[2]/folder/"src/bin/collect.rs") for k,folder in
                                      [("natural","engine"),("confirm","live-engine"),("screen_replay","screen-engine")]}
    save(OUT/"model-index.json",index)
    logdir=REPO.parent
    def iso(t):return datetime.fromtimestamp(t,timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    ledger={}
    for key,paths in {"natural":["rep11a-natural.log"],"training":["rep11a-train.log"],"devlive":["rep11a-devlive.log"],
        "confirm":[p.name for p in logdir.glob("rep11a-confirm-4*.log")],"screen_replay":["rep11a-screens.log"],
        "initial_compile":["rep11a-build.log"],"core_parity_and_indexes":["rep11a-index.log"],
        "feature_cache":["rep11a-encode-dag.log"],"development_scoring":["rep11a-offline.log"]}.items():
        stats=[(logdir/name).stat() for name in paths];begin=min(v.st_ctime for v in stats);end=max(v.st_mtime for v in stats)
        ledger[key]=dict(logs=paths,start=iso(begin),last_log_write=iso(end),elapsed_to_last_log_s=round(max(0,end-begin),1))
    save(OUT/"compute.json",dict(base="c56fa3e",platform=platform.platform(),logical_cpus=os.cpu_count(),torch=torch.__version__,
        accelerator=torch.cuda.get_device_name(0),shanghai_clock=ledger,prepared=iso(time.time()),
        completed_natural=16384,cf_menus=read(OUT/"data-index.json")["groups"],cf_branches=read(OUT/"data-index.json")["branches"],
        isolation_fresh_replays=120,supplementary_screen_decisions=832589,development_live_runs=256*3,confirm_live_runs=4096*3,screen_replay_worlds=16384,frozen_prefix_parity_worlds=16,
        concurrent_native_workers=dict(natural=12,devlive=4,confirm=9,screen_replay=12),batch_size=96,matched_updates=2048,
        train_seconds={arm:max(r["seconds"] for r in curves if r["arm"]==arm) for arm in "BC"},
        note="Windows log creation to last write; empty logs time only command start. Concurrent phases overlap. Screen replays share natural ancestors. Initial integration and timing probes excluded from research panels."))
if __name__=="__main__":
    if "screens" in sys.argv:screen_index()
    if "meta" in sys.argv:meta()
