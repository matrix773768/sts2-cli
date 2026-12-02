"""Supplement the fresh panel with all world-disjoint archived Act 3 holdout entrances."""
from collections import Counter
import json
import shutil
from confirm import (NIGHT,WORK,RESULT,EXE,OUT,REPO,assets,archive,collect,groups_for,read,
                     read_checkpoint,save,workers,zipped)
from metrics import combat_metrics,natural
from roots import development

def main():
    index=read(RESULT/"evaluation-index.json")
    frozen=read(assets.verify(index["lock"]))
    excluded=set(frozen["full"]+frozen["donors"])
    for seeds in read(OUT/"library.json")["worlds"].values():excluded.update(seeds)
    for encs in groups_for(read_checkpoint(NIGHT/"latest.pt")["state"],final_bank=True).values():
        for rows in encs.values():excluded.update(r["seed"] for r in rows)
    excluded.update(r["seed"] for r in development())
    entries=[]
    for key in ("panel","panel-rare"):
        data=zipped(REPO/f"experiments/m1-rep-6b/{key}.json.gz")
        entries.extend(r for r in data if r["act"]==3 and r["seed"] not in excluded)
    assert len({(r["seed"],tuple(r["prefix"])) for r in entries})==len(entries)
    path=WORK/"late-roots.json.gz"
    if not path.exists():archive(path,entries)
    assert zipped(path)==entries
    out=dict(roots=assets.entry(path),n=len(entries),worlds=len({r["seed"] for r in entries}),
             by_boss=dict(Counter(str(r["boss"]) for r in entries)),models={})
    jobs=[dict(r,task="C",sample=False,eval=True,rng=r["seed"],local=True,upgrade=True,temperature=1.5,prune=True) for r in entries]
    for key,rec in index["models"].items():
        folder=WORK/key/"late"
        folder.mkdir(exist_ok=True)
        for label,n in (("weights","capacity.bin"),("meta","capacity.json")):
            shutil.copyfile(assets.verify(rec[label]),folder/n)
        with workers(EXE,folder) as w:rows=collect(w,jobs)
        assert all(r["valid"] and r["id"]==j["id"] for j,r in zip(jobs,rows,strict=True))
        stats={}
        for boss in (0,3,4):
            part=[natural(r) for j,r in zip(jobs,rows) if j["boss"]==boss]
            if part:stats[str(boss)]=combat_metrics(part)
        out["models"][key]=dict(ledger=archive(folder/"episodes.json.gz",rows),by_boss=stats)
    (RESULT/"late.json").write_text(json.dumps(out,indent=2)+"\n")
    print(out["n"],out["worlds"],out["by_boss"])
if __name__=="__main__":main()
