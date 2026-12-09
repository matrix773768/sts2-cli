"""Frozen OUTER-4 inputs, disjoint natural panels, and supervised job entry."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.with_name(n)) for n in ("BuildValueScale","OuterValue")]
from bs_paths import ASSET, BV, OV, OUT as BS, POLICY, REPO, open_pin, pin, read, save, sha

BASE="f714a5c408f42915ad1d2236e869a7a4abaa3463"
OV2_BASE="5390d3d0cbbda469f47233f9a878276c2f1a5f9d"
OUT=REPO/"experiments/m1-rep-20-outer-4"
RAW=ASSET/"experiment-logs/rep20-outer-4/first"
BUILD=ASSET/"engine-builds/rep20-outer-4"
WEIGHTS=ASSET/"checkpoints/rep20-outer-4/first"
CHINA=timezone(timedelta(hours=8))
DOMAINS={"engineering":(4022490000,64),"pilot":(4022491000,512),"screen":(4022492000,512),"confirm":(4022500000,4096)}


def deadline(phase):
    return datetime.fromisoformat(read(OUT/"clock.json")[phase]).timestamp()


def play_plan(role):
    amended=OUT/"plan-confirm-amended.json"
    return amended if role=="confirm" and amended.exists() else OUT/f"plan-{role}.json"


def git(*args):
    return subprocess.check_output(["git",*args],cwd=REPO,text=True).strip()


def initialize():
    assert not (OUT/"clock.json").exists()
    assert git("rev-parse","HEAD")==git("rev-parse","refs/remotes/origin/research/m1-rep-9d2a")==BASE
    assert git("branch","--show-current")=="research/m1-rep-9d2a"
    assert not git("status","--short","--untracked-files=no")
    assert git("rev-parse",BASE+"^")==OV2_BASE
    start=datetime.now(CHINA)
    clock={"started":start.isoformat()}
    for phase,min_from_start in (("production",180),("fit_latest",223),("confirm_latest",337),("recovery",340),("hard",360)):
        clock[phase]=(start+timedelta(minutes=min_from_start)).isoformat()
    policy=sha(POLICY)
    identity=read(POLICY)
    assert identity["id"]=="B2-NBC" and identity["ending_guard"] is None
    assert identity["outside_identity"]=={"card_reward":"B-XL@32000","other":"REP-5"}
    old=read(OV/"model-sealed.json")
    bv=read(BV/"model-sealed.json")
    progress=read(BS/"model-sealed.json")
    assert old["best_step"]==bv["best"]==3072 and old["policy"]==bv["policy"]==policy
    assert progress["best"]["BV64-PROGRESS"]["step"]==12288
    for source in (OV,BS):
        archive=read(source/"archive.json")
        assert archive.get("policy",archive.get("formal_policy_sha256"))==policy
        assert archive["external_sha256" if source==BS else "external_index_sha256"]==sha(source/"external-index.json.gz")
    models={"OV1":old["best"],"old_BV":bv["weights"],"PROGRESS":progress["best"]["BV64-PROGRESS"]["file"]}
    for item in (*models.values(),identity["engine"],identity["jb"],identity["b40"],*identity["outside"].values()):
        open_pin(item)
    lineage=read(BS/"lineage.json")
    prior=lineage["earlier_world_ranges"] | {"BS3/"+k:v for k,v in lineage["domains"].items()}
    for role,(lo,n) in DOMAINS.items():
        for name,(start_range,span) in (prior|DOMAINS).items():
            assert role==name or lo+n<=start_range or start_range+span<=lo,(role,name)
    manifests={}
    for role in ("train","dev","confirm"):
        source=OV/f"production-{role}.json"
        ledger=read(source)
        lo,span=read(OV/"lineage.json")["domains"][role]
        seeds={r["spec"]["seed"] for r in ledger["pins"]}
        assert len(seeds)==len(ledger["pins"]) and all(lo<=s<lo+span for s in seeds)
        manifests[role]=dict(manifest=sha(source),count=len(seeds),range=[lo,span],legacy_labels=sha(OV/f"labels-{role}.json"))
    train_range=manifests["train"]["range"]
    for role in ("dev","confirm"):
        start_range,span=manifests[role]["range"]
        assert start_range>=train_range[0]+train_range[1]
        assert not any(start_range<lo+n and lo<start_range+span for lo,n in lineage["domains"].values())
    freeze=read(BS/"training-freeze.json")
    assert all(sha(BS/name)==h for name,h in freeze["sample_sources"].items())
    save(OUT/"source-lock.json",dict(base=BASE,ov2_commit=OV2_BASE,policy=policy,models=models,prior=prior,
         new=DOMAINS,history=manifests,old_bv_archive=sha(BS/"archive.json"),bv_training=sha(BS/"training-freeze.json"),
         real_Z_mask="OUTER-2 unchanged for both arms",new_history_worlds=False))
    save(OUT/"clock.json",clock)
    print(clock,flush=True)


if __name__=="__main__":
    module,*args=sys.argv[1:]
    if module=="initialize":
        initialize()
    else:
        import guard
        assert module in {"op_native","op_accept","op_play","op_labels","op_train","op_eval","op_assay"}
        guard.HERE,guard.OUT,guard.RAW=HERE,OUT,RAW
        os.environ["FAST1_DEADLINE"]=read(OUT/"clock.json")["hard"]
        raise SystemExit(guard.supervise(module,args))
