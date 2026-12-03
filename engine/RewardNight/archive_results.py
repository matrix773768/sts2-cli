"""Index immutable assets, including each rollout ledger, donor shard, restart and winning tape."""
from night_inputs import *

def release():
    seal=read(LOG/"sealed.json")
    if (LOG/"makeup-complete.json").is_file():
        from replay_win import verify
        verify(OUT/"first-clear.json.gz",receipt=True)
    pins={name:assets.entry(LOG/name) for name in ("initial.json","pilot.json","restored.json","reward-proof.json","shutdown-proof.json","accepted.json",
            "course.sqlite","supervisor.json","sealed.json","confirm-lock.json","ledger.json","training-curve.json.gz","development-curve.json.gz","hp-distributions.json.gz",
            "dev-panel.json.gz","final-panel.json.gz","train.log")}
    if (LOG/"training-end.json").exists():pins["training-end.json"]=assets.entry(LOG/"training-end.json")
    for name in ("makeup-lock.json","makeup-complete.json"):
        if (LOG/name).is_file():pins[name]=assets.entry(LOG/name)
    for key in ("interruption-1767/incident.json","interruption-1767/committed.pt","interruption-1767/train.log","interruption-1767/candidate-weights.json","io-recovery-test.json","publication-retries.jsonl"):
        if (LOG/key).exists():pins[key]=assets.entry(LOG/key)
    groups={}
    for name in ("updates","supply","dev","final","full-replication","inventory","windows","victories","observed-victories","independent-verifications","unrecovered-victories"):
        groups[name]=[assets.entry(p) for p in sorted((LOG/name).rglob("*")) if p.is_file() and not p.name.endswith(".writing")]
    for tag,rec in seal["bests"].items():
        pin=read(MODEL/(tag+"-best")/"index.json")
        assert (pin["update"],pin["weights"])==(rec["u"],rec["weights"])
        for item in pin["files"].values():assets.verify(item)
    checkpoints={p.parent.name:read(p) for p in MODEL.glob("*/index.json")}
    for name in ("start","natural-best","late-best","full-best","pilot","restored-pilot"):
        assert name in checkpoints
    dedup=set();files=0
    for cp in checkpoints.values():
        for r in cp["files"].values():
            if r["path"] not in dedup:assets.verify(r);dedup.add(r["path"]);files+=1
    save(LOG/"external-files.json.gz",groups)
    branches={"initial":INDEX["best"],"baseline":INDEX["initial"],"latest":seal["latest"],"latest_native":seal["export"],
              "latest_meta":assets.entry(assets.verify(seal["export"]).parent/"capacity.json"),"snapshots":checkpoints}
    save(OUT/"checkpoints.json",branches);save(OUT/"compute.json",read(LOG/"ledger.json"))
    if (LOG/"full-replication/result.json").exists():
        save(OUT/"full-replication-results.json",read(LOG/"full-replication/result.json"))
    wins=[]
    for group in ("victories","observed-victories"):
        for item in groups[group]:
            x=zipped(assets.verify(item));r=x["original"]
            replay=x["independent"] if "independent" in x else x["replays"][0]
            assert r["actions_hash"]==replay["actions_hash"] and r["status"]==replay["status"]=="Victory"
            assert not r["interventions"] and not replay["interventions"] and len(replay["tape"])==r["steps"]
            policy=x.get("policy",x.get("model"));job=x.get("protocol",x.get("job"))
            wins.append(dict(source=x.get("partition","replication" if "replication-" in item["path"] else "primary"),
                             seed=r["seed"],steps=r["steps"],action_hash=r["actions_hash"],passed=replay["pass"],interventions=replay["interventions"],
                             sample=job["sample"],temperature=job["temperature"],rng=job["rng"],native_model=policy,
                             snapshots={k:v["update"] for k,v in checkpoints.items() if v["weights"]==policy["sha256"]},
                             weight=policy["sha256"],evidence=item))
    primary=sum(g["wins"] for g in read(LOG/"ledger.json")["final"].values())
    more=sum(g["wins"] for g in read(LOG/"full-replication/result.json")["policies"].values()) if (LOG/"full-replication/result.json").exists() else 0
    assert len(groups["victories"])==primary+more
    save(OUT/"verified-victories.json",dict(primary=primary,replication=more,wins=wins))
    save(OUT/"asset-index.json",dict(native=assets.entry(EXE),outside=assets.entry(OUTSIDE/"capacity.bin"),external=assets.entry(LOG/"external-files.json.gz"),
          groups={k:len(v) for k,v in groups.items()},core=pins,verified_checkpoint_files=files))
    if (LOG/"makeup-complete.json").is_file():
        from reconcile_evaluation import reconcile
        reconcile()
if __name__=="__main__":
    release()
    from finish import finish
    finish()
