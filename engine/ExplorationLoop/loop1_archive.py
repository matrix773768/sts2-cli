"""Verify the model chains, external fingerprints, and Windows Job shutdown."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from time import time

from loop1_paths import ARMS,CLOCK,EXTENSION,HERE,LOOP0,OUT,RAW,REPO,cutoff,open_pin,pin,read,save,sha
from loop_archive import job_stats,refs_in
from pipeline import digest
from runtime_audit import identity
from shared_paths import HARD,OUT as SEARCH1,PINS


def model_chain(progress):
    base=progress["base"]
    count={}
    cross=[]
    used={e["seed"] for e in read(OUT/"pilot-plan.json")["entries"]}
    used.update(e["seed"] for e in read(OUT/"pilot-next-plan.json")["entries"])
    dev={e["job"]["seed"] for path in ("panel.json","natural-panel.json")
         for entries in read(HARD/path)["panels"].values() for e in entries}
    gen_plans={}
    for file in sorted(OUT.glob("gen-*-plan.json")):
        stage=read(file)
        current={e["seed"] for e in stage["entries"]}
        assert len(current)==len(stage["entries"])
        assert used.isdisjoint(current) and dev.isdisjoint(current)
        used.update(current)
        gen_plans[stage["gen"]]=stage
    for arm,points in progress["points"].items():
        prior=base
        complete=0
        accepted=0
        available=0
        total=0
        for g,r in enumerate(points,1):
            assert r["gen"]==g
            prod=r["production"]
            tr=r["training"]
            design=gen_plans[g]
            assert prod["plan"]==digest(design) and prod["complete"]
            assert prod["policy"]["arm"]==arm and prod["policy"]["roll"]==ARMS[arm]
            assert prod["policy"]["weight"]==(base if arm=="FIX" else prior)
            assert tr["learning"]["state_parent"]==prior
            assert tr["learning"]["weight"]!=prior
            assert tr["source_count"]==len(design["entries"])
            assert sum(tr["coverage"].values())==len(tr["selected"])==sum(design["quotas"].values())
            assert tr["verified_naturals"]==tr["source_count"] and tr["verified_conditionals"]==tr["produced_conditionals"]
            assert tr["learning"]["cpu_value_difference_HP"]<.0005
            assert tr["learning"]["group_presentations"]==4*len(tr["selected"])
            prior=tr["learning"]["weight"]
            assert r["evaluation"]["policy"]["weight"]==prior
            assert r["evaluation"]["policy"]["roll"]==96
            assert all(p["verified"]<=p["expected"] for p in r["evaluation"]["panels"].values())
            accepted+=tr["conditionals"]
            available+=tr["verified_conditionals"]
            total+=tr["verified_naturals"]
            complete+=1
            cross.append(dict(arm=arm,gen=g,production=prod["policy"]["weight"],weight=prior,
                              train_groups=len(tr["selected"]),independent_routes=tr["conditionals"],
                              natural=tr["source_count"],synthetic_slots=tr["nominal_slots"]-tr["conditionals"]))
        count[arm]=dict(complete=complete,trained_routes=accepted,produced_verified=available,verified_natural=total)
    return dict(count=count,source_worlds=len(used),development_worlds=len(dev),overlap=0,arms=cross)


def capability_reviews(progress):
    result=read(OUT/"final.json")
    levels={}
    for arm,variants in result["choices"].items():
        history=progress["points"][arm]
        assert variants["latest"]["weight"]==history[-1]["training"]["learning"]["weight"]
        levels[arm]={}
        for mode,key in variants.items():
            point=result["results"].get(arm,{}).get(mode)
            if point is None:
                levels[arm][mode]=dict(status="pending",point=key)
                continue
            assert point["point"]==key
            if point.get("archived_frozen_baseline"):
                assert key["weight"]==progress["base"]
                levels[arm][mode]=dict(status="verified_archived_baseline",point=key,Hard=1024,Natural=481)
                continue
            panels=point["result"]["panels"]
            assert panels["Hard"]["expected"]==1024 and panels["Natural"]["expected"]==481
            counts={p:q["verified"] for p,q in panels.items()}
            levels[arm][mode]=dict(status="verified" if counts=={"Hard":1024,"Natural":481} else "partial",
                                   point=key,**counts)
    if EXTENSION:
        stage=read(OUT/"extension-result.json")
        assert stage["targets"]==EXTENSION["targets"]
        assert stage["completed"]=={a:len(q) for a,q in progress["points"].items()}
    return levels


def main():
    assert time()<cutoff("deadline")
    progress=read(OUT/"generation-progress.json")
    result=model_chain(progress)
    result["capability"]=capability_reviews(progress)
    jobs={p.name:read(p) for p in sorted((OUT/"jobs").glob("*.json"))}
    assert jobs and all(r["active_after"]==0 for r in jobs.values())
    assert {"loop1_source","loop1_cycle"}.issubset({q["module"] for q in jobs.values() if not q["exit"]})
    reports=[REPO/"docs"/f"m1-rep-14-loop-1-{stem}.md" for stem in ("contract","results")]
    reports.append(REPO/"docs/m1-rep-14-loop-progress.md")
    source_raw=read(OUT/"source-catalog.json")
    states=[]
    ledgers=[q for q in sorted(OUT.iterdir()) if q.is_file() and q.name not in ("assets.json","archive.json")]
    for q in ledgers:
        if q.suffix==".json":states.append(read(q))
    frozen=dict(runtime=identity(),sidecar=read(SEARCH1/"build.json")["binary"],
                source={k:PINS[k] for k in ("greedy","combat","card_rewards","outside","outside_metadata")})
    found=refs_in([*states,frozen])
    # Modes which reuse existing source or development traces retain links
    # through the existing verified repositories and public budget mesh.
    for path in sorted(RAW.rglob("*.log")):
        q=pin(path)
        found[q["path"]]=q
    for q in jobs.values():
        ref=pin(RAW/q["log"])
        found[ref["path"]]=ref
    def verify(ref):
        assert time()<cutoff("deadline")
        path=open_pin(ref)
        assert "bytes" not in ref or path.stat().st_size==ref["bytes"]
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(verify,found.values()))
    manifests=OUT/"assets.json"
    save(manifests,dict(external=[found[k] for k in sorted(found)],loop0=sha(LOOP0/"archive.json"),
                        indexing=source_raw,initial=progress["base"],frozen=frozen))
    save(OUT/"archive.json",dict(result=result,finish=datetime.now().astimezone().isoformat(),
                    elapsed=time()-cutoff("start"),base=CLOCK["base"],clock=CLOCK,extension=EXTENSION,
                    reports={p.name:sha(p) for p in reports},
                    code={p.name:sha(p) for p in sorted(HERE.glob("loop1_*.py"))},
                    jobs={k:sha(OUT/"jobs"/k) for k in jobs},active=sum(q["active_after"] for q in jobs.values()),
                    resources={k:job_stats(q) for k,q in jobs.items()},
                    failed=[k for k,q in jobs.items() if q["exit"]],
                    assets_verified=len(found),ledgers={p.name:sha(p) for p in [*ledgers,manifests]}))
    print("archive",len(found),"fingerprints",len(jobs),"jobs",result["count"],flush=True)


if __name__=="__main__":
    main()
