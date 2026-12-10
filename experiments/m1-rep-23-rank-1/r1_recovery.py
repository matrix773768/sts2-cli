"""Verify and admit saved whole menus from the interrupted third-round job."""
from argparse import ArgumentParser
from datetime import datetime, timedelta
import subprocess
import sys

from r1_entry import BASE, LOCAL, ROOT, open_pin, pin, read, save

DIRECTORY = "recovery-intake-v1"
INTERRUPTED = "production-round3-v1"
MISSING = (699,704,*range(706,1022))
PROCESS_NAMES = ("rep22_act2_0","rep22_act2_hive_progress","rep23_rank1_card")


def accepted(folder,plan):
    manifest=folder/"recovery.json"
    if not manifest.is_file():
        return None
    data=read(manifest)
    assert data["kind"]=="interrupted_whole_menus" and data["plan"]==plan
    assert data["source"]==INTERRUPTED and data["missing"]==list(MISSING)
    assert data["windows_job_receipt"] is None and data["job_cpu_seconds"] is None
    assert data["process_check"]["matching"]==[]
    rows=data["accepted"]
    assert len(rows)==704 and {r["index"] for r in rows}==set(range(1022))-set(MISSING)
    return rows


def intake(started):
    from r1_plan import conditions
    from rank_inventory import read_gzip
    first=datetime.fromisoformat(started)
    assert first.tzinfo and datetime.now(LOCAL)>=first
    bounds=dict(base=BASE,started=first.isoformat(),budget_seconds=11607)
    for label,seconds in (("production_end",46*60),("fit_latest",84*60),("confirm_end",11607-24*60),("hard",11607)):
        bounds[label]=(first+timedelta(seconds=seconds)).isoformat()
    original=ROOT/INTERRUPTED
    plan_file=ROOT/"plan-v1/plan.json"
    plan=read(plan_file)
    assert plan["base"]==BASE
    plan_ref=pin(plan_file)
    source_config=pin(original/"config.json")
    assert read(open_pin(source_config))["plan"]==plan_ref
    assert not any((original/"jobs").glob("*.json")) and not (original/"result.json").exists()
    names=",".join("'"+n+"'" for n in PROCESS_NAMES)
    result=subprocess.run(["powershell","-NoProfile","-Command",
        "Get-Process -Name "+names+" -ErrorAction SilentlyContinue | Select-Object ProcessName,Id | ConvertTo-Json -Compress; exit 0"],
        capture_output=True,text=True,check=True)
    assert not result.stdout.strip(),result.stdout
    check=dict(time=datetime.now(LOCAL).isoformat(),names=PROCESS_NAMES,matching=[])
    rows=[]
    progress=[]
    for path in sorted((original/"progress").glob("train3-*.json")):
        r=read(path)
        assert r["role"]=="train3" and r["valid"] and r["retained"]==32
        index=r["index"]
        source=plan["sources"]["train"][index]
        x=read_gzip(r["menu"])
        open_pin(r["proof"])
        assert x["role"]=="train3" and x["index"]==index and x["valid"]
        assert x["menu"]==source["menu"] and x["proof"]==r["proof"]
        assert x["counts"]==r["counts"] and x["counts"]["FULL"]==32 and not r["counts"].get("technical")
        root=x["root"]
        scheduled=list(conditions(x["menu"],root["source"],root["pool"],"train3"))
        assert len(scheduled)==len(x["scenarios"])==8
        for v,keys in zip(x["scenarios"],scheduled,strict=True):
            assert v["scenario"] in keys and len(v["options"])==4
            assert all("technical" not in o and o["h"]==root["source"]["max"] and o["L"]==o["h"]-o["Y"]
                       for o in v["options"])
        rows.append(r)
        progress.append(pin(path))
    assert len(rows)==704 and {r["index"] for r in rows}==set(range(1022))-set(MISSING)
    out=ROOT/DIRECTORY
    out.mkdir(exist_ok=False)
    save(out/"clock.json",bounds)
    logs=list(original.glob("r1_native-*.log"))
    assert len(logs)==1
    save(out/"recovery.json",dict(kind="interrupted_whole_menus",source=INTERRUPTED,plan=plan_ref,
         source_config=source_config,source_log=pin(logs[0]),original_clock=pin(ROOT/"clock.json"),
         process_check=check,windows_job_receipt=None,job_cpu_seconds=None,
         last_durable=datetime.fromtimestamp(max(open_pin(p).stat().st_mtime for p in progress),LOCAL).isoformat(),
         accepted=rows,progress_receipts=progress,restored_battles=22528,missing=list(MISSING)))
    assert accepted(out,plan_ref)==rows
    print("reused",len(rows),22528,"missing",len(MISSING),"hard",bounds["hard"],flush=True)


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("started")
    intake(parser.parse_args().started)
