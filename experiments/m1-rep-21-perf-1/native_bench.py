"""Reuse the PERF-0 benchmark entry points with explicitly selected native artifacts."""
import os
import sys

from bench import PREVIOUS, ROOT, open_pin, read
from op_paths import save
from proof_adapter import NativeBuildProof

sys.path.append(str(PREVIOUS))
import worker as reference

original_init = reference.init_worker
original_work = reference.work


def artifact(run):
    return read(ROOT / run / "artifact.json")["binary"]


def mode():
    return os.environ["PERF21_TUNING"], os.environ["PERF21_ARTIFACT"]


def initialize(panel, profile):
    original_init(panel,profile)
    lab=reference.SESSION[0]
    variant, name = mode()
    if variant == "original":
        return
    exe = open_pin(artifact(name)) if variant!="actor-original" else None
    if panel == "build":
        lab.check.close()
        lab.check = NativeBuildProof(exe,cache=variant.startswith("cache"),meters=variant.endswith("meters"))
    elif panel in ("battle", "run"):
        bridge = lab.bridge if panel == "run" else lab.lab
        if exe is not None:
            bridge.exe = exe
        execute = bridge.run
        lab.search_receipts = []
        audit_actor = variant in {"actor-original","actor-check"}
        if audit_actor:
            os.environ["FAST1_VERIFY_LOGITS"] = "1"

        def with_profile(request,*args,**kwargs):
            result = execute(dict(request,perf21_search=variant in {"search-on","duplicates","actor-check","memo-metered","memo-shadow"},
                                  perf21_duplicates=variant=="duplicates",perf21_actor_cache=variant.startswith("memo-"),
                                  perf21_actor_shadow=variant=="memo-shadow"),*args,**kwargs)
            if "perf21_search" in result[0]:
                lab.search_receipts.append(result[0]["perf21_search"])
            if audit_actor:
                checks, logits, _, _ = read(bridge.work / "actor-checks.json")
                lab.search_receipts.append(dict(bitwise_actor_calls=checks,bitwise_logits=logits))
            return result

        bridge.run = with_profile


def work(row, panel, variants):
    lab = reference.SESSION[0]
    result = original_work(row,panel,variants)
    if panel=="build" and hasattr(lab.check,"receipts"):
        result["native_proof"] = list(lab.check.receipts)
        lab.check.receipts.clear()
    if hasattr(lab,"search_receipts"):
        result["search_profile"] = list(lab.search_receipts)
        lab.search_receipts.clear()
    return result


def trial(manifest, panel, variant, name, workers, limit="0"):
    memo_modes={"memo-on","memo-metered","memo-shadow"}
    allowed = {"build":{"original","baseline-meters","cache-meters","cache"},
               "battle":{"original","search-off","search-on","actor-original","actor-check","duplicates"} | memo_modes,
               "run":{"original","search-off","search-on"} | memo_modes}
    if variant not in allowed.get(panel,{}):
        raise ValueError((panel,variant))
    os.environ.update(PERF21_TUNING=variant,PERF21_ARTIFACT=name)
    reference.init_worker = initialize
    reference.work = work
    reference.native(panel,int(workers),int(limit),False,True,manifest)


def negative(output, build_name):
    from chance_runtime import Proof
    from paths22 import configure
    from native22 import p
    from live_runtime import proof_job
    from op_paths import BS, open_pin
    configure(output)
    manifest = read(PREVIOUS / "panels.json")
    suite = manifest["battle"]
    selected = [next(r for r in suite if r["tier"]==tier and r["hp"]==hp and r[kind]>0)
                for tier,hp,kind in (("ordinary","low","C"),("elite","low","B"),("boss","full","B"))]
    old = Proof(open_pin(read(BS / "native-proof.json")["binary"]),False)
    new = NativeBuildProof(open_pin(artifact(build_name)),meters=True)
    rows = []
    try:
        for entry in selected:
            archived = next(r for r in read(open_pin(entry["source"])) if r["job"]["id"]==entry["id"])
            job = archived["job"]
            evidence = archived["evidence"]
            common = p.full(job["seed"],task="C",open=True,outer_query=evidence["query"])
            actual = common | {"paired_audit":evidence["actions"]}
            quote = (evidence["conditional_C"] or evidence["conditional_B"])[0]
            short = [req for s in quote["samples"] if (req:=proof_job(dict(job=common | {
                "outer_battle_prefix":evidence["actions"][:quote["step"]]}),s)) is not None]
            assert short and len({j["paired_sample"] for j in short})>=2
            query = actual["outer_query"]
            changed_hp = max(1,evidence["entry"]["entered"]["max"] - int(evidence["entry"]["entry_hp"]==evidence["entry"]["entered"]["max"]))
            assert changed_hp != evidence["entry"]["entry_hp"], entry["id"]
            # The changed valid HP is tested with an empty tape so it cannot be mistaken for
            # an invalid action due to a changed battle. Both paths must restore the new HP.
            reqs = [actual,*short,actual | {"outer_query":query | {"hp":changed_hp},"paired_audit":[]},
                    actual | {"outer_query":query | {"hp":0}},
                    actual | {"outer_query":query | {"enc":"invalid-perf21-encounter"}},
                    actual | {"outer_query":query | {"prefix":[65535,*query["prefix"]]}},
                    actual | {"outer_battle_prefix":[65535]},*reversed(short),actual]
            expected=old.check(reqs)
            got=new.check(reqs)
            assert expected==got and got[0]==got[-1]==evidence["actual_proof"],entry["id"]
            start=1+len(short)
            assert got[start]["outer_root"]["entry_hp"]==changed_hp
            rejected=[r["reason"] for r in got[start+1:start+5] if r["status"]=="UnsupportedEntry"]
            assert len(rejected)==4
            rows.append(dict(id=entry["id"],proofs=len(got),rejected=rejected,changed_hp=changed_hp,meters=new.receipts[-1]))
    finally:
        old.close()
        new.close()
    save(output / "result.json",dict(exact=True,rows=rows,artifact=artifact(build_name)))
