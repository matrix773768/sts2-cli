"""Check partition separation, paired native invariants, archive identity, and one threshold trigger."""
import json
import gzip
from collections import Counter
from evaluate import REPO, WORK, assets, load, save, MODELS, pool, run, job

def main():
    roots=load("roots.json.gz")
    worlds={r["seed"] for r in roots}
    panel=load("latest.json.gz")
    night=assets.resolve("checkpoints/rep7b1-night-01")
    frozen=REPO/"experiments/m1-rep-7b1/recommended.json"
    contract=json.loads(frozen.read_bytes())["contract"]
    production=assets.resolve("engine-builds/rep7b-v1/target/release/rep4a1.exe")
    assert assets.sha(production)==contract["native"]
    lib=json.loads((REPO/"experiments/m1-rep-7b/library.json").read_bytes())["worlds"]
    lock=json.loads(assets.resolve("experiment-logs/rep7b1-night-final-01/lock.json").read_bytes())
    reserved=dict(dev7b=lib["dev"],confirm7b=lib["confirm"],night_donor=lock["donors"],night_full=lock["full"])
    for key in ("panel","panel-rare"):
        with gzip.open(REPO/f"experiments/m1-rep-6b/{key}.json.gz") as f:reserved[key]=[r["seed"] for r in json.load(f)]
    overlaps={k:sorted(worlds.intersection(s)) for k,s in reserved.items()}
    assert not any(overlaps.values()),overlaps
    last=[]
    for d in sorted(night.glob("worker-*")):
        j=json.loads((d/"jobs.json").read_bytes())
        ep=json.loads((d/"episodes.json").read_bytes())
        last.append([d.name,len(j),len(ep),all(r.get("eval") for r in j),(d/"rollout.bin").stat().st_size])
    info=json.loads((REPO/"experiments/m1-rep-7b1-final/evaluation-index.json").read_bytes())
    for k in ("R3","combat","latest"):
        assets.verify(info["models"][k]["weights"])
    idx={(r["id"],r["pct"],r["sample"]):r for r in panel}
    for name in ("direct","natural"):
        for x in load(name+".json.gz"):
            k=(x["id"],x.get("pct",0),x.get("sample",True))
            if k in idx:
                for field in ("actions_hash","reward","status","entry_hp"):assert idx[k][field]==x[field]
    root=next(r for r in roots if r["seed"]==95043154 and r["boss"]==2)
    with pool("latest",label="-trigger") as w:
        pair=run(w,[dict(job(root,h),one_step=True,detail=True) for h in (0,100)])
    trigger=[]
    for x in pair:
        board=x["detail"][0]["board"]
        trigger.append(dict(seed=root["seed"],id=root["id"],hp=board["hp"],powers=board["powers"],relics=board["relics"]))
    assert trigger[0]["relics"]==trigger[1]["relics"]
    assert trigger[0]["hp"]<trigger[1]["hp"] and trigger[0]["powers"]!=trigger[1]["powers"]
    save("trigger.json.gz",trigger)
    archive={k:assets.entry(WORK/(k+".json.gz")) for k in ("roots","inventory","history","panel","reconstructed","natural","latest","repeats","R3","combat","parity","phases","direct","trigger","case")}
    impl=production.parents[2]/"engine/src"
    manifest=dict(baseline="8d35cc1eabbaa50c6ef5979ad3e019a25db60716",archived=archive,models={k:{f:MODELS[k][f] for f in ("weights","meta")} for k in ("R3","combat","latest")},
                  production=assets.entry(production),reward_sources=[assets.entry(impl/p) for p in ("bin/collect.rs","environment.rs")],
                  diagnostic=[assets.entry(assets.resolve("engine-builds/"+n+"/target/release/rep4a1.exe")) for n in ("rep9a","rep9a-phases")],
                  overlaps=overlaps,night_final_workers=last)
    print(last,trigger)
    (REPO/"experiments/m1-rep-9a/assets.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
if __name__=="__main__":main()
