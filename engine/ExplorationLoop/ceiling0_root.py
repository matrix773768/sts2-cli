"""Recover pilot public frames and a separately held physical Oracle diagnostic export."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import os
import shutil
import subprocess
import sys
from time import perf_counter

from ceiling0_paths import ASSET, OUT, RAW, REPO, digest, pin, read, save
from special_portfolio_data import get

SRC=ASSET/"engine-builds/infra-fast-1/first/compact-source/rep12f-v1"


def build(home):
    src=home/"engine"
    Receipt=OUT/"root-build.json"
    if Receipt.is_file():
        from ceiling0_paths import checked
        return checked(read(Receipt)["binary"])[0]
    shutil.copytree(SRC,src,dirs_exist_ok=True)
    shutil.copyfile(OUT/"native_root.rs",src/"src/bin/ceiling0_root.rs")
    suffix=(OUT/"native_private.inc.rs").read_text(encoding="utf8")
    f=src/"src/environment.rs"
    with f.open("a",encoding="utf8") as out:
        out.write("\n"+suffix)
    with (src/"Cargo.toml").open("a",encoding="utf8") as out:
        out.write('\n[[bin]]\nname="ceiling0_root"\npath="src/bin/ceiling0_root.rs"\nrequired-features=["rep3-probe"]\n')
    tool=REPO.parent/"infra3a-tools"
    bins=next((tool/"build-rustup/toolchains").glob("*/bin"))
    linker=next(bins.parent.rglob("*gcc.exe"))
    target=home/"target"
    env=dict(os.environ,PATH=str(bins)+os.pathsep+os.environ["PATH"],CARGO_TARGET_DIR=str(target),
             CARGO_HOME=str(tool/"build-cargo"),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(linker))
    cmd=[bins/"cargo.exe","--config",tool/"local.toml","build","--offline","--release","-j","10","--features","rep3-probe",
         "--bin","ceiling0_root","--manifest-path",src/"Cargo.toml"]
    log=home/"build.log"
    with log.open("wb") as stream:
        subprocess.run(cmd,env=env,cwd=REPO,stdout=stream,stderr=subprocess.STDOUT,check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW,timeout=360)
    exe=target/"release/ceiling0_root.exe"
    save(Receipt,dict(binary=pin(exe),source_environment=pin(SRC/"src/environment.rs"),log=pin(log),
         information="public and private on distinct files; no external policy gets the private file"))
    return exe


def recover():
    folder=RAW/"root-bridge"
    exe=build(folder)
    w=get(read(OUT/"source.json")["roster"])
    jobs=folder/"prefix-jobs.private.json"
    vis=folder/"pilot.public.json"
    prv=folder/"pilot.oracle-private.json"
    save(jobs,[r["job"] for r in w])
    t=perf_counter()
    subprocess.run([exe,jobs,vis,prv],cwd=REPO,check=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=45)
    values=read(vis)
    private=read(prv)
    opened=[]
    counters=Counter()
    for case,v,p in zip(w,values,private,strict=True):
        assert v["observation"]["board"]["hp"]==case["entry_hp"] and v["encounter"]==case["enc"]
        assert p["seed"]==case["seed"]
        assert all(probe["equal"] for probe in p["fairness"]),p["fairness"]
        for probe in p["fairness"]:
            counters[probe["mode"]+"_tested"]+=probe["tested"]
            counters[probe["mode"]+"_changed"]+=any(probe[k] for k in (
                "private_draw_changed","private_combat_rng_changed","private_legacy_rng_changed"))
        s=v["observation"]
        opened.append(dict(enc=case["enc"],public_digest=digest(s),hand=len(s["board"]["hand"]),
             deck=len(s["deck"]),visible_choice=s["board"]["choice"] is not None,legal=len(s["menu"]),modes=p["fairness"]))
    save(OUT/"roots.json",dict(coverage=len(opened),public=pin(vis),oracle_private=pin(prv),jobs=pin(jobs),
             native_public_invariance=counters,observations=opened,wall=perf_counter()-t))
    print("Frozen native public root observations",len(opened),dict(counters),flush=True)


def loss_sweep():
    started=perf_counter()
    native=RAW/"root-bridge"
    exe=build(native)
    losses=[r for r in get(read(OUT/"source.json")["index"]) if not r["win"]]
    assert len(losses)==788
    folder=native/"historic-losses"
    folder.mkdir(exist_ok=True)
    chunks=[losses[i:i+48] for i in range(0,len(losses),48)]
    def task(chunk):
        label=str(chunk[0]["seed"])
        job=folder/(label+"-prefix.private.json")
        save(job,[r["job"] for r in chunk])
        modes=[]
        for which in ("first","cold"):
            vis=folder/f"{label}-{which}.public.json"
            secret=folder/f"{label}-{which}.oracle-private.json"
            subprocess.run([exe,job,vis,secret],check=True,cwd=REPO,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90)
            modes.append((vis,secret))
        aa,bb=([read(v),read(s)] for v,s in modes)
        counters=Counter()
        index=[]
        for case,p,q,r,s in zip(chunk,*aa,*bb,strict=True):
            assert p["encounter"]==case["enc"] and p["observation"]["board"]["hp"]==case["entry_hp"]
            assert q["seed"]==s["seed"]==case["seed"]
            flags=dict(public_equal=p==r,private_equal=q["snapshot"]==s["snapshot"],
                       draw_equal=q["snapshot"]["physical_draw"]==s["snapshot"]["physical_draw"],
                       hidden_probe_passed=all(t["equal"] for t in q["fairness"]))
            counters.update(k for k,value in flags.items() if value)
            index.append(dict(id=case["id"],encounter=case["enc"],public=digest(p),private=digest(q["snapshot"]),**flags))
        return dict(totals=counters,rows=index,files=[pin(p) for group in modes for p in group],prefix=pin(job))
    total=Counter()
    index=[]
    with ThreadPoolExecutor(10) as pool:
        for receipt in pool.map(task,chunks):
            index.append(receipt)
            total.update(receipt["totals"])
    out=folder/"index.private.json.gz"
    save(out,index)
    files=[ref for batch in index for ref in (*batch["files"],batch["prefix"])]
    save(OUT/"boss-loss-roots.json",dict(roots=len(losses),matches=total,index=pin(out),files=files,wall=perf_counter()-started,
         scope="two cold restores from original physical prefix in 0.113.0, no external model or alternative continuation"))
    print("Strict native cold Boss loss restores",len(losses),dict(total),flush=True)


if __name__=="__main__":
    loss_sweep() if sys.argv[1:]==["--loss-index"] else recover()
