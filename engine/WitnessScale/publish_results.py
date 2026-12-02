"""Publish portable result, cache and model indexes. Verify all referenced external objects."""
import json
from datetime import datetime, timezone
from scale_config import *
from panels import lock

NATURAL_KEYS=("all","Normal","Elite","Boss","Act1","Act2","Act3","Boss1","Boss2","Boss3","Boss4")
TACTIC_KEYS=("routes","actions","exact_sequence","known_good","met_effect","met_vector","alternative_effect","win",
            "prep_then_effect","reached_prep","matched_prep","different","above_greedy","better_rank","worse_rank")


def publish():
    selected=js(RUN/"selected.json");best=selected["tag"];tags=["A","old-5",best]
    confirm=js(RUN/"confirmation.json");dev=js(RUN/"dev-analysis.json");tactic=js(RUN/"tactic-analysis.json")
    cache=js(RUN/"cache-build.json");index=js(RUN/"input-index.json")
    fit=js(RUN/"fit-input.json");audit=js(RUN/"data-audit.json");sel=js(RUN/"selection.json")
    previous=js(REPO/"experiments/m1-rep-9c0/checkpoints.json")
    old_stages=js(old_ref(OLD/"curves.json"))
    new_stages=js(RUN/"curves.json")
    exposure={}
    for axis in ("world","family","root","group"):
        counts={int(k):v for k,v in sel[axis+"_counts"].items()}
        total=sum(n*freq for n,freq in counts.items())
        assert total==sel["routes"]
        exposure[axis]=dict(raw=sum(counts.values()),effective=total**2/sum(n*n*freq for n,freq in counts.items()),
                            maximum_share=max(counts)/total)
    contract=dict(exposure_by_equal_route_mass=exposure,upstream_release=OLD_LEDGER["input_manifest"],nested_contract="experiments/m1-rep-9c0/selection-contract.json",
        nested_object=assets.entry(old_ref(OLD_CACHE/"learning-routes.json.gz")),routes=assets.entry(RUN/"routes.json.gz"),
        eligibility_sql="WitnessLearning/select_routes.py::QUERY; same root, HP, start, horizon, different actual signature and a real greedy comparator; original local dominance or observed win over loss",
        candidate_unit="global route signature; occurrence counts deduplicate exact episode, interval and signature; group key is root, HP, public state, horizon",
        route_length=[2,16],partition="frozen REP-9B.1 learning only, exclude protected worlds and cross-partition route signatures",
        breadth="Keep exact original 2400 first. Add distinct start states round-robin by increasing per-world and per-family caps 1,2,3,4,6,8. Then allow a second distinct route from a start or group.",
        per_world_limit=8,per_family_limit=8,per_root_limit=6,per_group_limit=2,
        ranking="paired signature repeats, actual terminal win improvement, setup combo, full turn, local dominance, stable hash",
        objective="24 route minibatches. Each full pass includes every selected route once. Normalize inverse sqrt public-state multiplicity within each route; use the same nominal 1/24 coefficient in the final partial batch.",
        optimizer=dict(algorithm="Adam",lr=.00012,temperature=1.5,clip=1.,seed=TRAIN_SEED),
        selection=sel,audit=audit["sets"],partition_overlap=audit["overlap"])
    save(RESULT/"selection-contract.json",contract)
    save(RESULT/"cache-index.json",dict(format=index["format"],identity={k:index[k] for k in ("library","encoder","weights")},
        segments=index["segments"],legacy=index["legacy"],pinned_snapshot=assets.entry(RUN/"input-index.json"),
        key=["immutable_episode_id","zero_based_combat_decision_ordinal"],reader="engine/WitnessScale/store.py::Frames.read",
        route_metadata=dict(routes=assets.entry(RUN/"routes.json.gz"),nested_labels=assets.entry(old_ref(OLD_CACHE/"learning-labels.json.gz")),
            increment_labels=assets.entry(RUN/"increment-labels.json.gz"),validation_routes=assets.entry(old_ref(OLD_CACHE/"validation-routes.json.gz")),
            validation_labels=assets.entry(old_ref(OLD_CACHE/"validation-labels.json.gz"))),
        preparation=cache,warm_read=audit["warm_read"],reuse_test=js(RUN/"reuse-check.json")))
    ck=dict(initial=PIN,initial_export=js(MODELS/"initial/files.json"),old_best=previous["best"],
            best=dict(tag=best,files=js(MODELS/best/"files.json")),latest=dict(tag="new-50",files=js(MODELS/"new-50/files.json")),
            selection=selected,overworld=OLD_LEDGER["outside"],
            stages=[dict(epoch=q["epoch"],updates=q["updates"],weights=q["checkpoint"]) for q in new_stages],
            update_matched={s:dict(position=js(MODELS/s/"position.json"),files=js(MODELS/s/"files.json"))
                         for s in ("update-500","update-2000","update-5000")},
            parameter_checks=js(RUN/"weight-check.json"))
    save(RESULT/"checkpoints.json",ck)
    curves=[]
    for kind,stages in (("old",old_stages),("new",[dict(epoch=0,updates=0,metrics=fit["baseline"],gradient_seconds=0)]+new_stages)):
        for q in stages:
            n=q["epoch"];tag=kind+"-"+str(n) if n else "A"
            free=(tactic["tables"][tag]["all"] if tag in tactic["tables"] else None)
            if free is None:
                stats=js(OLD/"outcomes.json")["autonomy"][str(n)]["all"]
                free={k:round(stats["means"][k]*stats["n"]) for k in ("met_effect","exact_sequence","win","known_good","met_vector","alternative_effect")}
                free["routes"]=stats["n"]
            curves.append(dict(series=kind,epoch=n,updates=q["updates"],
                gradient_seconds=q.get("training_seconds",q.get("gradient_seconds")),learning=q["metrics"]["learning"]["subsets"]["all"],
                validation=q["metrics"]["validation"]["subsets"]["all"],critic_mae=q["metrics"]["validation"]["critic_mae"],
                mechanism_output_mae=q["metrics"]["validation"]["auxiliary_mae"],free=free,dev=dev["tables"][tag]["all"]))
    save(RESULT/"learning-curves.json",dict(stages=curves,matched={t:dev["tables"][t]["all"] for t in ck["update_matched"]},
                                            paired_development=dev["comparisons"]))
    save(RESULT/"tactical-strata.json",dict(models={tag:{k:{m:v[m] for m in TACTIC_KEYS} for k,v in tactic["tables"][tag].items()}
            for tag in tags},paired=tactic["comparisons"],complete=assets.entry(RUN/"tactic-analysis.json")))
    files=[assets.entry(p) for folder in (RUN,MODELS) for p in sorted(folder.rglob("*")) if p.is_file() and not p.is_relative_to(RESULT)]
    order=("design.json","selected.json","confirm-roots.json.gz","confirm-A-score.json","confirm-old-5-score.json","confirm-"+best+"-score.json")
    chronology={name:datetime.fromtimestamp((RUN/name).stat().st_mtime,timezone.utc).isoformat() for name in order}
    save(RESULT/"ledger.json",dict(freeze=FREEZE,chronology_utc=chronology,initial=PIN,rep5=OLD_LEDGER["outside"],engines=[OLD_LEDGER["packed_native"],OLD_LEDGER["independent_native"]],
        design=lock(),selected=selected,fit=js(RUN/"fit-complete.json"),input_check={k:fit[k] for k in fit if k!="parameters"},
        donors={k:js(RUN/(k+"-donors.json")) for k in ("dev","confirm")},confirmation=dict(
            natural={tag:{k:v for k,v in confirm["natural"]["tables"][tag].items() if k in NATURAL_KEYS} for tag in tags},
            paired=confirm["natural"]["comparisons"],full=confirm["full"],complete=assets.entry(RUN/"confirmation.json")),
        diagnostics={tag:dict(critic=js(RUN/(tag+"-critic.json")),mechanisms=js(RUN/(tag+"-mechanisms.json"))) for tag in tags},
        run_files=files,bytes=sum(r["size"] for r in files),cache_segments=index["segments"],new_training_experience=0,ppo_updates=0))


def verify():
    report=js(RESULT/"ledger.json");ck=js(RESULT/"checkpoints.json");cache=js(RESULT/"cache-index.json")
    def refs(node):
        if isinstance(node,dict):
            if all(k in node for k in ("path","size","sha256")):yield node
            else:
                for v in node.values():yield from refs(v)
        elif isinstance(node,list):
            for v in node:yield from refs(v)
    objects={}
    for p in RESULT.glob("*.json"):
        for r in refs(js(p)):
            if r["path"] in objects:assert objects[r["path"]]["sha256"]==r["sha256"]
            objects[r["path"]]=r
    for r in objects.values():assets.verify(r)
    assert report["freeze"]==FREEZE and report["new_training_experience"]==report["ppo_updates"]==0
    best=max(ck["selection"]["development"],key=lambda q:(q["wins"],q["total_hp"],-int(q["tag"][4:])))
    assert best["tag"]==ck["best"]["tag"] and best["weights"]==ck["best"]["files"]["weights"]
    assert set(report["confirmation"]["natural"])=={"A","old-5",best["tag"]}
    assert ck["initial_export"]["weights"]["sha256"]==PIN["weights"]["sha256"]
    assert cache["reuse_test"]["native_sessions"]==0 and not any(js(RESULT/"selection-contract.json")["partition_overlap"].values())
    chronology=report["chronology_utc"]
    assert datetime.fromisoformat(chronology["design.json"])<=datetime.fromisoformat(chronology["selected.json"])
    assert datetime.fromisoformat(chronology["selected.json"])<=datetime.fromisoformat(chronology["confirm-roots.json.gz"])
    from native_jobs import held_worlds
    seen=held_worlds()|set(map(int,gz(LIB/"world-partitions.json.gz")["worlds"]))
    reserved=js(LIB/"partition.json")
    seen.update(range(reserved["new_world_start"],reserved["new_world_start"]+reserved["new_world_count"]))
    for name in ("eval-lock.json","replication-eval-lock.json"):
        old=js(old_ref(OLD/name))
        seen.update(old["donors"]+old["full"])
    design=report["design"]
    for name in ("dev","confirm"):
        spec=design[name];worlds=set(range(spec["start"],spec["start"]+spec["donors"]))
        first=spec["start"]+design["full_offset"];full=set(range(first,first+spec["full"]))
        assert worlds.isdisjoint(full|seen) and full.isdisjoint(seen)
        roots=gz(RUN/(name+"-roots.json.gz"));assert {r["seed"] for r in roots}<=worlds
        if name=="confirm":
            for tag in ("A","old-5",best["tag"]):
                assert {r["seed"] for r in gz(RUN/(name+"-"+tag+"-full.json.gz"))}==full
        seen.update(worlds|full)
    print("Verified",len(objects),"distinct immutable external objects; selection, splits, cache and three-arm confirmation passed.")


if __name__=="__main__":
    if "--verify" in sys.argv:verify()
    else:publish()
