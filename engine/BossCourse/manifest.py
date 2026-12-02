"""Index immutable external data shards and the exact native sources used for reproducible offline runs."""
from common import *
from events import EVENT_EXE,EVENT_BUILD

def main():
    index={}
    for name in ("episodes","events","donors"):
        index[name]=[assets.entry(p) for p in sorted((WORK/name).glob("*.json.gz"))]
    index["data"]=[assets.entry(p) for p in sorted(WORK.iterdir()) if p.is_file() and p.name!="bundle-manifest.json.gz" and (p.name.endswith(".json.gz") or p.name.endswith(".sqlite"))]
    for name,folder in (("engine",BUILD/"engine"),("core",BUILD/"simulation"),("events-engine",EVENT_BUILD/"engine")):
        index[name]=[assets.entry(p) for p in sorted(folder.rglob("*")) if p.is_file() and
                     (p.suffix==".rs" or p.name in ("Cargo.toml","Cargo.lock")) and "target" not in p.parts]
    bundles=WORK/"bundle-manifest.json.gz";write(bundles,index)
    RESULT.mkdir(exist_ok=True,parents=True)
    payload=dict(baseline="d90ab67baa20a07f2f07492f17d6233aeb07af15",schema="rep9b/v0.1",
        default_reward="rep7b-v1",opt_in_reward="rep9b-linear-v1",training_updates=0,
        rep9a_manifest="experiments/m1-rep-9a/assets.json",models=INDEX["models"],
        outside=assets.entry(assets.resolve("experiment-logs/rep7b-outside-v1/rep5")/"capacity.bin"),
        native=[assets.entry(EXE),assets.entry(EVENT_EXE)],bundle=assets.entry(bundles),
        categories={k:dict(files=len(v),bytes=sum(f["size"] for f in v)) for k,v in index.items()},
        data={p.stem.split(".")[0]:assets.entry(p) for p in (WORK/"witness-v01.sqlite",WORK/"exposure.sqlite",WORK/"entrances.json.gz",
              WORK/"course-roots.json.gz",WORK/"acceptance.json.gz",WORK/"course-metrics.json.gz",WORK/"reward-metrics.json.gz",
              WORK/"tactic-metrics.json.gz",WORK/"verification.json.gz",WORK/"landmarks.json.gz")})
    path=RESULT/"assets.json";path.write_text(json.dumps(payload,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    # Independently reread all indexed bytes; no model/worker cache is needed to verify them.
    for group in read(assets.verify(payload["bundle"])).values():
        for f in group:assets.verify(f)
    for f in payload["native"]+[payload["outside"]]:assets.verify(f)
    for model in payload["models"].values():
        for key in ("weights","meta"):assets.verify(model[key])
    print(payload["categories"])
if __name__=="__main__":main()
