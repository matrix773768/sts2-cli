"""Publish small, relocatable ledgers; hash and verify the actual local assets."""
import platform
from settings import *

FREEZE = "0dfc11f53ce8c3138b0193c38b3ffba557298536"


def main():
    old=js(REPO/"experiments/m1-rep-9b1/ledger.json")
    manifest=assets.verify(old["manifest"])
    original=gz(manifest)
    upstream={Path(item["path"]).name:item for item in original["objects"]
              if Path(item["path"]).parent.name=="rep9b1-production-v1"}
    for key in ("catalog.sqlite","world-partitions.json.gz","partition.json"):
        assets.verify(upstream[key])
    for item in (old["native"],old["independent_native"],PIN["weights"],PIN["source"]):
        assets.verify(item)
    outside=assets.entry(assets.resolve("experiment-logs/rep7b-outside-v1/rep5/capacity.bin"))
    assert outside["sha256"]==js(REPO/"experiments/m1-rep-7b1-final/checkpoints.json")["outside_rep5_sha256"]
    curve=js(RUN/"curves.json")
    outcomes=js(RUN/"outcomes.json")
    best=js(MODELS/"best.json")
    latest=js(MODELS/"latest.json")
    assert best["epoch"]==min(curve,key=lambda q:q["metrics"]["validation"]["subsets"]["disjoint"]["route_nll"])["epoch"]
    assert latest["epoch"]==curve[-1]["epoch"]
    assert js(RUN/"replication-eval-lock.json")["replication_B"]==best["files"]["weights"]["sha256"]
    contract=dict(
        input_release=old["manifest"], sql="engine/WitnessLearning/select_routes.py::QUERY and choose",
        partition="frozen REP-9B.1 learning / validation, inherited worlds and ancestry",
        selection="same root, HP condition, public key, boundary kind, different actual signature and original greedy reference",
        improvement="weak six-component dominance with one strict gain OR observed win against observed greedy defeat",
        vector=["boss progress change (ordinary unknown mapped to neutral in comparator)","player HP delta","block delta",
                "energy delta","negative potions spent/discarded","observed HP damage"],
        route="2 to 16 consecutive native actions ending at C or terminal; full turn, E preparation flag, or terminal win improvement",
        exclusion="cross-partition exact route signatures and historical clinical probe worlds",
        strata_order=["verified","terminal","setup","local"],
        evidence="verified sampling stratum means at least two exact repeats. Official replicated also requires a freely chosen suffix. Eight fixed-world Actor RNG trials per tested template.",
        weights="one route per world/group, round-robin strata, fixed hash order, 24 whole routes per update; inside route inverse sqrt selected public state frequency normalized to one",
        teacher="legal chosen slot only; retain all observed positives; no advantage, outcome regression or auxiliary loss",
        input="public packed R3 state and legal physical candidate graph only; replay archive once; no future trajectories, world IDs, scores or returns enter actor features",
        model_selection="lowest disjoint validation route NLL over stages 0,1,5,10,20,50, ties earlier; no natural test data",
        optimizer=dict(type="Adam",learning_rate=.00012,gradient_norm=1.,temperature=1.5,seed=SEED),
        small_fit=dict(routes=24,steps=120,updates=200,learning_rate=.0008,reset="all tensors and optimizer"),
        selected=js(RUN/"selection.json"),verified=js(RUN/"selection-audit.json"))
    save(RESULT/"selection-contract.json",contract)
    save(RESULT/"checkpoints.json",dict(initial=PIN,overworld=outside,best=best,latest=latest,
            stages=[dict(epoch=r["epoch"],updates=r["updates"],files=r["checkpoint"]) for r in curve],
            parameter_audit=js(RUN/"weight-audit.json"),parameters=assets.entry(RUN/"parameters.json")))
    save(RESULT/"learning-curves.json",dict(small_fit=js(RUN/"small-fit.json"),
            stages=[dict(**{k:v for k,v in r.items() if k!="checkpoint"},autonomous=outcomes["autonomy"][str(r["epoch"])])
                    for r in curve]))
    objects=[assets.entry(path) for top in (CACHE,MODELS,RUN) for path in sorted(top.rglob("*"))
             if path.is_file() and not path.is_relative_to(RESULT)]
    ledger=dict(freeze=FREEZE,run=RUN_NAME,python=platform.python_version(),seed=SEED,
                input_manifest=old["manifest"],input_catalog=upstream["catalog.sqlite"],input_partition=upstream["world-partitions.json.gz"],
                packed_native=old["native"],independent_native=old["independent_native"],outside=outside,
                stages=dict(selection=js(RUN/"selection.json"),cache={p:js(RUN/(p+"-cache.json")) for p in ("learning","validation")},
                            input_check=js(RUN/"input-check.json"),training=js(RUN/"train-complete.json"),
                            numeric_audit=js(RUN/"numeric-audit.json")),
                primary_donors=js(RUN/"donors.json"),replication_donors=js(RUN/"replication-donors.json"),
                tests=outcomes,historical_probes={tag:js(RUN/(tag+"-probes.json")) for tag in "AB"},
                sizes=dict(files=len(objects),total_bytes=sum(r["size"] for r in objects)),
                artifacts=objects,ppo_updates=0,new_training_episodes=0)
    save(RESULT/"ledger.json",ledger)


def verify_release():
    """Read-only acceptance; also exercise a corrupted identity and the cache label boundary."""
    import struct
    import xml.etree.ElementTree as ET
    from cache_inputs import frame, WIDTH
    from native_jobs import held_worlds
    ledger=js(RESULT/"ledger.json")
    assert ledger["freeze"]==FREEZE and ledger["new_training_episodes"]==ledger["ppo_updates"]==0
    refs=ledger["artifacts"]
    assert len({r["path"] for r in refs})==len(refs)==ledger["sizes"]["files"]
    assert sum(r["size"] for r in refs)==ledger["sizes"]["total_bytes"]
    for ref in refs:
        assets.verify(ref)
    first=refs[0]
    try:
        assets.verify(dict(first,sha256="0"*64))
    except ValueError:
        pass
    else:
        raise AssertionError("tampered content digest accepted")
    # Outcome, old policy score and old value in the transport header cannot be actor features.
    payload=b"".join(struct.pack("<I",0) for width in WIDTH)
    def sample(lp,value,reward,combat):
        return struct.pack("<IfffB",0,lp,value,reward,combat)+payload
    assert frame(sample(-.1,10,100,1),0)[2]==frame(sample(-9,-5,-7,1),0)[2]
    try:
        frame(sample(0,0,0,0),0)
    except AssertionError:
        pass
    else:
        raise AssertionError("noncombat frame entered actor cache")
    old=js(REPO/"experiments/m1-rep-9b1/ledger.json")
    assert ledger["input_manifest"]==old["manifest"]
    reserved=js(LIB/"partition.json")
    library_worlds=set(map(int,gz(LIB/"world-partitions.json.gz")["worlds"]))
    library_worlds.update(range(reserved["new_world_start"],reserved["new_world_start"]+reserved["new_world_count"]))
    used=library_worlds | held_worlds()
    for prefix in ("","replication-"):
        lock=js(RUN/(prefix+"eval-lock.json"))
        donors=set(lock["donors"]);full=set(lock["full"])
        assert donors.isdisjoint(full) and used.isdisjoint(donors|full)
        used|=donors|full
        for tag in "AB":
            assert {r["seed"] for r in gz(RUN/(prefix+tag+"-full.json.gz"))}==full
            assert {r["seed"] for r in gz(RUN/(prefix+tag+"-natural.json.gz"))}<=donors
    stages=js(RESULT/"learning-curves.json")["stages"]
    assert [row["epoch"] for row in stages]==[0,1,5,10,20,50]
    assert all(row["autonomous"]["all"]["n"]==600 for row in stages)
    assert js(RESULT/"checkpoints.json")["best"]==js(MODELS/"best.json")
    chart=RESULT/"learning-curve.svg"
    if chart.exists():
        assert ET.parse(chart).getroot().tag.endswith("svg")
    print("Verified",len(refs),"external assets,",ledger["sizes"]["total_bytes"],"bytes; partitions, checkpoints and cache checks passed.")


if __name__=="__main__":
    if "--verify" in sys.argv:
        verify_release()
    else:
        main()
