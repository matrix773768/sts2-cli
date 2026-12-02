"""Lock candidates and disjoint new worlds before reading a confirmation outcome."""
from collections import Counter
from contextlib import contextmanager
import gzip
import json
import random
import shutil
from observer import EXE, HERE
from contract import EXE as PRODUCTION, OUT, REPO, assets
from policy import base, parent, setup, publish, PARENT
from checkpoint import read_checkpoint, directory
from course import groups_for

RESULT = REPO/"experiments/m1-rep-7b1-final"
WORK = assets.resolve("experiment-logs/rep7b1-night-final-01")
NIGHT = directory("rep7b1-night-01")

def read(p):
    return json.loads(p.read_bytes())

def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    data=json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2).encode()
    if p.exists():
        assert read(p)==json.loads(data),p
    else:
        p.write_bytes(data+b"\n")

def zipped(p):
    with gzip.open(p,"rb") as f:return json.load(f)

def archive(p,obj):
    if p.exists():
        assert zipped(p)==obj,p
        return assets.entry(p)
    temp=p.with_suffix(".writing")
    with gzip.open(temp,"wt",encoding="utf8",compresslevel=3) as f:
        json.dump(obj,f,separators=(",",":"),allow_nan=False)
    temp.replace(p)
    return assets.entry(p)

@contextmanager
def workers(exe,folder,n=8):
    w=base.Workers(exe,base.EXP.parent,folder,n)
    try:
        w.publish()
        yield w
    finally:w.close()

def collect(w,jobs):
    result=[]
    for offset in range(0,len(jobs),32):
        chunk=jobs[offset:offset+32]
        rows=[r for d in w.collect(chunk) for r in read(d/"episodes.json")]
        assert [(r["seed"],r["rng"]) for r in rows]==[(j["seed"],j["rng"]) for j in chunk]
        for j,r in zip(chunk,rows):
            if "id" in j:r["id"]=j["id"]
        result.extend(rows)
    return result

def config():
    c=read(NIGHT/"completion.json")
    r3=base.OUT/PARENT["file"]
    assert assets.sha(r3)==PARENT["gzip"]
    ck={"R3":dict(repo_path=r3.relative_to(REPO).as_posix(),sha256=PARENT["gzip"],raw=PARENT["raw"]),
        "u36":read(OUT/"recommended.json")["file"],"combat":c["best"]["combat"],
        "mechanism":c["best"]["mechanism"],"latest":c["latest"]}
    for k in list(ck)[1:]:assets.verify(ck[k])
    rng=random.Random(71202612)
    donors=rng.sample(range(3020000000,3030000000),192)
    full=rng.sample(range(3030000000,3040000000),512)
    groups=groups_for(read_checkpoint(NIGHT/"latest.pt")["state"],final_bank=True)
    excluded={r["seed"] for g in groups.values() for rows in g.values() for r in rows}
    for ids in read(OUT/"library.json")["worlds"].values():excluded.update(ids)
    assert excluded.isdisjoint(donors+full) and set(donors).isdisjoint(full)
    outside=assets.sha(base.OUTSIDE/"capacity.bin")
    assert outside==read(OUT/"recommended.json")["contract"]["outside"]
    obj=dict(checkpoints=ck,donors=donors,full=full,excluded_worlds=len(excluded),outside=outside,
             native=assets.entry(EXE),mode="greedy",donor="sampled frozen REP5 T=1.5",
             root_selection="all reached combat entries from all donor runs including unfinished runs",
             full_denominator="all 512 assigned starts",game="Ironclad A10 V0_113_0 NoSL")
    save(WORK/"lock.json",obj)
    return obj

def main():
    lock=config()
    def task(seed,kind="A",**kw):
        return dict(task=kind,seed=seed,rng=seed,sample=False,eval=True,local=True,upgrade=True,prune=True,temperature=1.5)|kw
    donor_dir=WORK/"donor"
    donor_dir.mkdir(exist_ok=True)
    for n in ("capacity.bin","capacity.json"):shutil.copyfile(base.OUTSIDE/n,donor_dir/n)
    rootfile=WORK/"roots.json.gz"
    if not rootfile.exists():
        with workers(EXE,donor_dir) as w:
            donors=collect(w,[task(s,sample=True,record_roots=True,local=False,upgrade=False) for s in lock["donors"]])
        roots=[]
        for r in donors:
            for e in r.get("entries",[]):
                pos=e["pos"]
                roots.append(dict(seed=r["seed"],prefix=r["tape"][:pos],id=f"{r['seed']}/{pos}",
                                  **{k:e[k] for k in ("floor","act","boss","room","enc")}))
        assert len({r["id"] for r in roots})==len(roots)
        archive(WORK/"donors.json.gz",donors)
        archive(rootfile,roots)
    roots=zipped(rootfile)
    old=read(REPO/"experiments/m1-rep-8a/config.json")["indices"]["historical"]
    histories=zipped(assets.verify(read(assets.verify(old))["roots"]))
    full=[task(s) for s in lock["full"]]
    natural=[task(r["seed"],"C")|r for r in roots]
    hist=[task(r["seed"],"C",detail=True)|r for r in histories]
    # The legacy forced tapes are used only to diagnose legal combo availability and ranks.
    witnesses=zipped(REPO/"experiments/m1-rep-6/mechanisms.json.gz")
    for name,ref in [("raiders-turn3",witnesses[0]),("five-card",witnesses[-1])]:
        j=next(j for j in hist if j["id"]==name)
        hist.append(dict(j,id=name+"-witness",force=ref["forced"]))
    assets_index={"lock":assets.entry(WORK/"lock.json"),"roots":assets.entry(rootfile),
                  "donors":assets.entry(WORK/"donors.json.gz"),"models":{}}
    used={}
    for key,pin in lock["checkpoints"].items():
        folder=WORK/key
        folder.mkdir(exist_ok=True)
        if key=="R3":
            cp=parent();db,h,*_=base.learner("R3",cp);base.publish(db,h,folder)
            reference=base.EXE
        else:
            cp=read_checkpoint(assets.verify(pin));db,h,*_=setup(cp);h.phase_at(cp["state"]["step"]);publish(db,h,folder)
            reference=PRODUCTION
        weights=assets.sha(folder/"capacity.bin")
        assert weights==cp["state"]["weights"]
        identity=(weights,assets.sha(folder/"capacity.json"))
        if identity in used:
            assets_index["models"][key]={"identical_to":used[identity]};continue
        used[identity]=key
        rec=dict(weights=assets.entry(folder/"capacity.bin"),meta=assets.entry(folder/"capacity.json"))
        # Both the metered run and the original binary get exactly the same public jobs.
        check=full[:8]+natural[:8]
        with workers(reference,folder,4) as w:
            refrows=collect(w,check)
        with workers(EXE,folder) as w:
            observed=collect(w,check)
            for left,right in zip(refrows,observed):
                for k in ("seed","rng","actions_hash","steps","status","final_hp","potions_used","floor","act","pass","boss"):
                    assert left[k]==right[k],(key,left["seed"],k)
            rec["parity"]=len(check)
            for group,jobs in [("natural",natural),("full",full),("history",hist)]:
                path=folder/(group+".json.gz")
                if not path.exists():
                    rows=collect(w,jobs)
                    if group!="full":
                        assert all(r["valid"] and r["status"] in ("BattleVictory","Death") for r in rows)
                    archive(path,rows)
                rows=zipped(path)
                assert [(r["seed"],r.get("id")) for r in rows]==[(j["seed"],j.get("id")) for j in jobs]
                rec[group]=assets.entry(path)
                print(key,group,len(rows),dict(Counter(r["status"] for r in rows)),flush=True)
        assets_index["models"][key]=rec
    save(RESULT/"evaluation-index.json",assets_index)
if __name__=="__main__":main()
