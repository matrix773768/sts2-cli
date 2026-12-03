"""Fixed-world diagnostics. Original executable is the reference for every comparison."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import tempfile
from shutil import copyfile

from observer import HERE, OBS, REPO
from night_inputs import EXE, OUT as NIGHT, OUTSIDE, Workers, assets, fight, full, read, rows, save, zipped

OUT=REPO/"experiments/m1-rep-10a1"
LOG=assets.resolve("experiment-logs/rep10a1-v1")
CAP=zipped(NIGHT/"first-clear.json.gz")
SEED=CAP["job"]["seed"]
PINS=read(NIGHT/"independent-evaluation.json")["frozen_weights"]
MODELS={k:PINS[k] for k in ("latest8213","9c1-best")}|{"u4096":CAP["model"],"u5313":PINS["10a-latest"]}
DEV={k:PINS[k] for k in ("latest8213","9c1-best","selected-full-best")}|{"u5313":PINS["10a-latest"]}
RNG=list(range(4101000000,4101000032))
WORLDS=list(range(4110100000,4110100128))

def pretty(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")

@contextmanager
def worker(tag,exe=EXE,count=8):
    pin=(MODELS|DEV)[tag]
    with tempfile.TemporaryDirectory(dir=LOG) as temp:
        folder=Path(temp)
        for name in ("capacity.bin","capacity.json"):
            copyfile(assets.verify(pin).parent/name,folder/name)
        os.environ["REP6B_OUTSIDE"]=str(OUTSIDE)
        w=Workers(exe,REPO/"experiments",folder,count)
        try:
            w.publish()
            yield w
        finally:
            w.close()

def original():
    for k in ("native","outside","model","meta","checkpoint"):
        assets.verify(CAP[k])
    assert assets.verify(CAP["native"])==EXE
    with worker("u4096",count=1) as w:r=rows(w,[CAP["job"]])[0]
    for key in ("seed","steps","status","actions_hash","floor","pass","interventions","tape"):
        assert r[key]==CAP["independent"][key],key
    assert r["steps"]==len(r["tape"])==623 and r["pass"]==[1,2,3,4] and r["status"]=="Victory"
    save(LOG/"donor-replay.json.gz",r)
    return r

def check_rows(group):
    assert all(not r["interventions"] for r in group)
    return group

def runs(w,jobs):
    data=[]
    for pos in range(0,len(jobs),8):
        data.extend(check_rows(rows(w,jobs[pos:pos+8])))
    return data

def collect():
    LOG.mkdir(exist_ok=True,parents=True)
    pretty(OUT/"contract.json",dict(base="d2a682e",capsule=assets.sha(NIGHT/"first-clear.json.gz"),models=MODELS,
         development_models=DEV,stored_formal_worlds=read(NIGHT/"independent-evaluation.json")["worlds"],
         development_worlds=[WORLDS[0],WORLDS[-1]],actor_rng=RNG,world=SEED,
         protocol="Each donor-world model runs one greedy and 32 temperature 1.5 full starts. Outside REP-5 shares the frozen run protocol. Each real donor combat gets the same 33 restarts per model, prefix replay from initial seed, pct=0, assist=false. Independent development starts are consecutive and greedy. No training."))
    r=original()
    roots=[dict(e,seed=SEED,prefix=r["tape"][:e["pos"]]) for e in r["entries"]]
    pretty(OUT/"fight-entries.json",roots)
    for tag in MODELS:
        with worker(tag) as w:
            jobs=[full(SEED,record_roots=True)]+[full(SEED,rng=n,sample=True,record_roots=True) for n in RNG]
            save(LOG/"same-world"/(tag+".json.gz"),runs(w,jobs))
            for root,g in zip(roots,r["settled"],strict=True):
                base=fight(root,0,measure_prefix=True)
                group=runs(w,[base]+[dict(base,rng=n,sample=True) for n in RNG])
                assert all(x["resources"]==group[0]["resources"] and x["entry_hp"]==g["entry"] for x in group)
                save(LOG/"fixed"/tag/f"{root['floor']:02}.json.gz",group)
        print("frozen",tag,flush=True)
    for tag in DEV:
        with worker(tag) as w:
            for pos in range(0,len(WORLDS),8):
                batch=runs(w,[full(n,record_roots=True) for n in WORLDS[pos:pos+8]])
                save(LOG/"development"/tag/f"{pos:03}.json.gz",batch)
        print("development",tag,flush=True)

def observation():
    r=zipped(LOG/"donor-replay.json.gz")
    with worker("u4096",OBS,1) as w:
        observed=rows(w,[dict(CAP["job"],review="all")])[0]
    def check(a,b):
        for k in ("seed","rng","status","steps","tape","actions_hash","settled","interventions","pass","entries","final_hp"):
            assert a[k]==b[k],(k,a["seed"],a["rng"])
    check(r,observed)
    assert [x["native"] for x in observed["detail"]]==r["tape"]
    save(LOG/"donor-observed.json.gz",observed)
    for tag in MODELS:
        ref=zipped(LOG/"same-world"/(tag+".json.gz"))
        with worker(tag,OBS) as w:
            for pos in range(0,len(ref),4):
                jobs=[full(SEED,rng=a["rng"],sample=i+pos!=0,record_roots=True,review="all") for i,a in enumerate(ref[pos:pos+4])]
                result=runs(w,jobs)
                for i,b in enumerate(result):
                    check(ref[pos+i],b)
                    save(LOG/"same-observed"/tag/f"{pos+i:02}.json.gz",b)
        print("same-world observed",tag,flush=True)
    for tag in DEV:
        with worker(tag,OBS) as w:
            for pos in range(0,len(WORLDS),8):
                ref=zipped(LOG/"development"/tag/f"{pos:03}.json.gz")
                batch=runs(w,[full(a["seed"],record_roots=True,review="act1") for a in ref])
                for i,b in enumerate(batch):
                    check(ref[i],b)
                    save(LOG/"dev-observed"/tag/f"{pos+i:03}.json.gz",b)
        print("development observed",tag,flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("frozen","observe"))
    if parser.parse_args().phase=="frozen":collect()
    else:observation()
