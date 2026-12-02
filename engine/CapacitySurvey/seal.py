"""Check protected inputs and issue the evidence and compute ledger after all QA passes."""
import argparse
from datetime import datetime,timezone,timedelta
from collections import Counter
from survey import *
from context_export import CTX
from posterior_build import POST_EXE

def main(started):
    start=datetime.fromisoformat(started);tz=start.tzinfo
    assert tz is not None
    protected=js(REPO/"experiments/m1-rep-9d0/ledger.json")
    keep=[*protected["protected_inputs"],protected["native"]]
    for tag in "BC":
        ckpt=js(REPO/"experiments/m1-rep-9d0/checkpoints.json")[tag]
        keep.extend([ckpt["adapter"],ckpt["native"]])
    for ref in keep:assets.verify(ref)
    primary=js(RESULT/"coverage.json")
    timing=js(RESULT/"compute.json")
    indices=[js(RESULT/(part+"-index.json")) for part in ("learning","validation")]
    shards=sum(len(i["shards"]) for i in indices)
    indexed=sum(e["bytes"] for i in indices for s in i["shards"] for e in [s["data"]]+([s["prefix"]] if "prefix" in s else []))
    response=js(RESULT/"conditional-response.json")
    validation=js(RESULT/"reader-acceptance.json")
    scales={}
    for key in ("all","historical/learning","historical/validation","natural/learning","natural/validation"):
        for t in "BC":
            meas=timing["timing"][key+"/"+t];n=primary[key]["arms"][t]["new_front"]
            seconds=meas["native_seconds"]+meas["decode_seconds"]
            scales[key+"/"+t]=dict(attempts=meas["trials"],novel=n,per_1000=1000*n/meas["trials"],
                per_measured_minute=60*n/seconds,per_native_minute=60*n/meas["native_seconds"])
    opts=sorted((OUT/"substitutions").glob("*.gz"))
    outside=[*OUT.glob("*.json"),*OUT.glob("*.json.gz"),*opts,*sorted((OUT/"pilot").glob("*/*.gz"))]
    extras=[assets.entry(p) for p in sorted(set(outside)) if p.is_file()]
    stages={}
    for source in ("natural","historical"):
        paths=sorted((OUT/"shards").glob("*/"+source+"-*.gz"))
        # Dedicated production process launch log and last completed shard bracket shared I/O.
        launch=REPO.parent/("rep9d1-prod-"+("hist" if source=="historical" else source)+".log")
        if NAME=="rep9d1-v1" and launch.exists():
            a=datetime.fromtimestamp(launch.stat().st_ctime,tz)
            b=datetime.fromtimestamp(max(p.stat().st_mtime for p in paths),tz)
            stages[source]=dict(launch=a.isoformat(),last_shard=b.isoformat(),seconds=(b-a).total_seconds())
    main_probe=js(RESULT/"main-prior-probe.json")
    counts=dict(main=timing["attempts"],pilot_candidate_trials=sum(len(g["attempts"]) for f in (OUT/"pilot").glob("*/*.gz") for g in gz(f)["groups"]),
        reference_replays_unique=js(RESULT/"boundary-acceptance.json")["parity"]["frozen_A_endpoint_parity"],
        reference_replay_passes=2 if NAME=="rep9d1-v1" else 1,
        main_repeat_attempts=sum(r["repeats"] for r in js(RESULT/"repeat-acceptance.json")),
        substitutions_unique=len(gz(OUT/"substitution-results.json.gz")),substitution_recording_passes=2 if NAME=="rep9d1-v1" else 1,
        conditional=sum(r["n"] for r in response["probability_cells"]),conditional_repeats=sum(r["reproduced"] for r in response["roots"]),
        independent_conditional_game_draws=sum(r["games"] for r in response["roots"]),main_opening_probes=len(main_probe),
        public_prefix_replays=timing["roots"],root_screens={k:js(OUT/(k+"-screen.json")) for k in ["natural","historical","plain","posterior"]})
    assert validation["samples"]=={"learning":23808,"validation":17024} and counts["main"]==31616 and counts["conditional"]==9216
    assert not any(r["eligible"] for r in main_probe)
    close=datetime.now(tz);elapsed=(close-start).total_seconds()
    assert elapsed>=0
    config=js(OUT/"contract.json")
    config.update(conditional_diagnostic=js(OUT/"plain-contract.json"),
        diagnostic_scope="A0 Ironclad without Neow, learning only; fresh public Seapunk opening, deterministic EndTurn to C",
        dataset="Only public state and assigned goal are inputs. Seeds, replay script, future reveal, observations and outcomes are not policy inputs.",
        study_start=started)
    save(RESULT/"contract.json",config)
    save(RESULT/"ledger.json",dict(freeze="0b6da65",inputs_verified=keep,executables=[assets.entry(p) for p in (EXE,CTX,POST_EXE)],
        index_files=[e["partition"]+"-index.json" for e in indices],indexed_files_bytes=indexed,
        data_shards=shards,full_prefix_shards=sum("prefix" in s for i in indices for s in i["shards"]),
        other_assets=extras,counts=counts,per_arm_yield=scales,production_windows=stages,
        conditional_execution_seconds=sum(r["wall_seconds"] for r in response["roots"]),
        started=start.isoformat(),sealed=close.isoformat(),elapsed_seconds_at_seal=elapsed,wall_budget_seconds=3600,
        native_timing="Worker-pool wall including transport; decoded time adds public joins/effect extraction. Shared compression and screening excluded from arm times. Whole production windows include shared I/O.",
        accounting="Unique accepted trials are separate from panel screening, smoke tests, independent verification and controlled substitutions. Retried setup/screening is included in total wall. No gradient updates."))
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--started",required=True)
    main(parser.parse_args().started)
