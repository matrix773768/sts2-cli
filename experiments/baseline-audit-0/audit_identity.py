"""Rehash the official policy, shared models, and frozen per-entry provenance."""
from pathlib import Path
import hashlib
import subprocess

from audit_entry import ACT2, ASSET, BASE, OUTER4, PANELS, POLICY, RANK1, REPO, open_pin, output, pin, read, save, sha
from paths22 import ROUTE


EXPERIMENTS = REPO / "experiments"
RANK0 = ASSET / "experiment-logs/rep23-rank-0"


def local(path):
    path=Path(path)
    if path.is_relative_to(ASSET):
        return pin(path)
    return dict(repo_path=path.relative_to(REPO).as_posix(),sha256=sha(path))


def refs(value):
    if isinstance(value, dict):
        if "path" in value and "sha256" in value:
            yield value
        else:
            for node in value.values():
                yield from refs(node)
    elif isinstance(value, list):
        for node in value:
            yield from refs(node)


def main():
    policy=read(POLICY)
    official=sha(POLICY)
    assert policy["id"]=="B2-NBC"
    assert (policy["version"],policy["player"],policy["ascension"],policy["save_load"])==(
        "0.113.0","Ironclad",10,False)
    assert policy["actor"]=="U5313" and policy["ending_guard"] is None
    assert policy["outside_identity"]=={"card_reward":"B-XL@32000","other":"REP-5"}
    assert policy["conditional"]==dict(policy="P-A",samples=2,margin_hp=1,
                                        strictly_greater=True,max_C_first_actions=4)
    assert {r["search"] for r in policy["routes"].values()}=={96}
    assert [policy["routes"][room]["chance"] for room in ("ordinary","elite","boss")]==[
        ["B","C"],["B"],["B"]]
    names={"outer4":"m1-rep-20-outer-4","perf1":"m1-rep-21-perf-1","act2":"m1-rep-22-act2-0",
           "rank0":"m1-rep-23-rank-0","rank1":"m1-rep-23-rank-1"}
    records={"outer4":OUTER4/"source-lock.json"} | {
        name:EXPERIMENTS/dirname/"archive.json" for name,dirname in names.items() if name!="outer4"}
    assert all(read(path)["policy"]==official for path in records.values())
    old=read(OUTER4/"plan-confirm-amended.json")
    current_path=ACT2/"confirm-v1/plan.json"
    current=read(current_path)
    for panel,plan in (("outer4",old),("act2",current)):
        lo,n=PANELS[panel]
        assert plan["policy"]==official and plan["seeds"]==list(range(lo,lo+n))
    assert current["actual_verification"]=="FULL" and current["act2_chance"]=="full"
    assert old["model_seal"]==sha(OUTER4/"model-sealed.json")
    historical=read(OUTER4/"source-lock.json")["models"]
    growth=read(OUTER4/"model-sealed.json")["best"]["Growth"]
    assert growth["step"]==2048
    models={"OV1-BV":historical["old_BV"],"OV1-OV":historical["OV1"],
            "Growth-BV":historical["PROGRESS"],"Growth-OV":growth["file"]}
    assert models==current["models"]

    backends={
        "outer4":OUTER4/"native.json",
        "act2":ACT2/"native-v3/artifact.json",
        "act2_query":ACT2/"native-query-v4/artifact.json",
        "rank0":RANK0/"rollout-wire-v1/artifact.json",
        "rank1":RANK1/"wire-v1/artifact.json",
    }
    frozen={name:read(path) for name,path in backends.items()}
    assert frozen["act2"]["binary"]==current["backend"]
    assert frozen["act2"]["upstream"]==frozen["outer4"]["collector"]
    assert frozen["act2"]["act2_proof"]==current["proofs"]
    assert frozen["rank0"]["parent"]==pin(backends["act2_query"])
    assert frozen["rank1"]["parent"]==pin(backends["rank0"])
    assert frozen["rank0"]["proof"]==frozen["rank1"]["proof"]
    natural={
        "rank0":RANK0/"delta-natural-v1/plan.json",
        "rank1":RANK1/"natural-v1/plan.json",
    }
    for name,plan in natural.items():
        assert read(plan)["wire"]==pin(backends[name])
    lineage=read(ROUTE/"provenance.json")["route"]
    assert all(policy[k]==lineage[p] for k,p in (("jb","jb"),("b40","hard"),("outside","outside")))

    perf_summary=EXPERIMENTS/names["perf1"]/"summary.json"
    perf_index=EXPERIMENTS/names["perf1"]/"external-index.json"
    perf_archive=read(records["perf1"])
    perf_repo=[]
    for path in (perf_summary,perf_index):
        local_ref=local(path)
        raw=path.read_bytes()
        blob=subprocess.check_output(["git","show",f'{BASE}:{local_ref["repo_path"]}'],cwd=REPO)
        digest=hashlib.sha256(blob).hexdigest()
        assert digest==perf_archive["research_files"][path.name]
        assert raw==blob or raw.replace(b"\r\n",b"\n")==blob
        perf_repo.append(local_ref | {"git_blob_sha256":digest})
    perf_entries=read(perf_summary)
    perf_builds={k:v for k,v in perf_entries.items() if k in
                 {"run-original","run-v1","search-v1","proof-v1","memo-run-bin"}}
    assertions=dict(condition_key="B uses first_world_key(seed, absolute step). C uses online-C, seed:step, K2.",
                    route="First-act Route-W reads real_boss_win; use base then smallest legal ID on ties.",
                    legal="OV checks unique IDs and base membership, finite complete scores and public projections.",
                    old="Rank0/Rank1 default rank=False. Their opt-in card message is absent from Old.",
                    terminal="Historical OUTER-4 stops on first boss settlement. ACT2-0 records the same "
                             "settlement before native interlude/Act II. The audit stop is downstream of the stamp.",
                    performance="PERF-1 counters, memo activation, and proof/BUILD optimizations use separately "
                                "identified research paths. The formal declarations retain B2-NBC.")
    checked={}
    for item in refs([policy,models,frozen,list(perf_builds.values())]):
        path=open_pin(item)
        checked[item["path"]]=item | {"bytes":path.stat().st_size}
    files=("engine/OuterPolicy/op_play.py","engine/OuterPolicy/op_features.py","engine/ChanceRoute/native22.py",
           "engine/OuterBuild/official20.py","experiments/m1-rep-22-act2-0/act2_play.py",
           "experiments/m1-rep-22-act2-0/act2_proof.py","experiments/m1-rep-23-rank-0/rank_rollout.py",
           "experiments/m1-rep-23-rank-1/r1_play.py","experiments/m1-rep-23-rank-1/r1_wire.py")
    for file in files:
        assert not subprocess.check_output(["git","diff","--name-only",BASE,"--",file],cwd=REPO)
    report=dict(base=BASE,policy=local(POLICY),shared=policy,checks=assertions,declared=official,
                manifests={k:local(v) for k,v in records.items()},executables=frozen,models=models,
                identity_plans={"outer4":local(OUTER4/"plan-confirm-amended.json"),"act2":local(current_path)}
                | {k:local(p) for k,p in natural.items()},sources=[local(REPO/file) for file in files],
                perf_refs=perf_repo,perf_builds=perf_builds,verified=checked)
    save(output()/"identity.json",report)
    print("Official policy",official,"individual external fingerprints",len(checked),flush=True)


if __name__=="__main__":
    main()
