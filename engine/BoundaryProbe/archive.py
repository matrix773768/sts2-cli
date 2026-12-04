"""Verify frozen identities, ledger counts and local links before the final Git commit."""
from paths import *
from collections import Counter
import re
def finalize():
    seal=read(OUT/"formal-seal.json")
    assert all(sha(HERE/name)==v for name,v in seal["code"].items())
    assert sha(EXE)==seal["new_exe"] and sha(BASE/"target/release/rep12a1_default.exe")==seal["original"]
    for item in seal["frozen"].values():assert sha(ASSET/item["path"])==item["sha256"]
    assert read(OUT/"shutdown.json")["drained"] and not read(OUT/"shutdown.json")["interrupted"]
    raw={};all_ids={}
    for stage,arms in [("dev",["A","0.1","0.25","0.5","H"]),("formal-battle",seal["battle_arms"]),("formal-run",seal["run_arms"])]:
        if stage=="formal-run" and not (OUT/(stage+"-metrics.json")).exists():continue
        result=read(OUT/(stage+"-metrics.json"));ids=[]
        for arm in arms:
            rows=[];paths=sorted((LOG/stage/arm).glob("*.json.gz"))
            for p in paths:
                block=read(p);assert block["native_verified"]
                rows.extend(block["rows"])
            keys={(r["world"],r.get("entry_step",0)) for r in rows};assert len(keys)==len(rows)
            ids.append(keys)
            raw[stage+"/"+arm]=dict(shards=len(paths),rows=len(rows),worlds=len({w for w,e in keys}))
            for r in rows:
                assert all(m["chosen"]<len(m["raw"])==len(m["probe"])==len(m["actions"]) for m in r["menus"])
                for m in r["menus"]:
                    assert all(x==y for x,y,t in zip(m["raw"],m["probe"],m["terminal"]) if t)
                    if m["deploy"]:assert r["actions"][m["step"]:m["step"]+len(m["actions"][m["chosen"]])]==m["actions"][m["chosen"]]
            complete=result["arms"][arm]["metrics"]["all"]
            if len(rows)==result["matched"]:
                if stage=="formal-run":assert sum(r["clear"] for r in rows)==complete["clear"]
                else:assert sum(r["win"] for r in rows)==complete["wins"] and abs(sum(r["hp"] for r in rows)/len(rows)-complete["hp"])<1e-8
        assert len(set.intersection(*ids))>=result["matched"]
        all_ids[stage]={w for w,e in set.intersection(*ids)}
    assert all(not (a&b) for i,a in enumerate(all_ids.values()) for b in list(all_ids.values())[i+1:])
    files=[]
    for p in sorted(LOG.rglob("*")):
        if p.is_file() and p.suffix!=".part":
            files.append(dict(path=p.relative_to(ASSET).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
    write(OUT/"asset-index.json.gz",files)
    core=ASSET/"engine-builds/rep12a1-v1/simulation/crates/sts2-core/src"
    def binding(p):
        return dict(path=p.relative_to(ASSET).as_posix(),size=p.stat().st_size,sha256=sha(p))
    write(OUT/"deployment.json",dict(native=binding(EXE),original=binding(BASE/"target/release/rep12a1_default.exe"),
        independent_tape_auditor=binding(ASSET/"engine-builds/rep12b-audit-v1/target/release/rep12b.exe"),
        score=seal["frozen"]["old_value"],source_inputs=[binding(p) for p in [BASE/"engine/src/bin/collect.rs",BUILD/"engine/src/bin/collect.rs",BUILD/"engine/src/public.rs",
            BUILD/"engine/Cargo.toml",*(core/f for f in ("lib.rs","cards.rs","combat_loop.rs","run_manager.rs","blindfold.rs"))]],
        code=seal["code"],paths_relative_to="sts2-assets"))
    jobs={p.stem:read(p) for p in sorted((LOG/"queue").glob("*.done"))}
    write(OUT/"compute-ledger.json",dict(start=START,deadline=END,end=time.time(),jobs=jobs,shutdown=read(OUT/"shutdown.json"),quiet=read(OUT/"compute-envelope.json"),
        performance=read(OUT/"performance-switch.json") if (OUT/"performance-switch.json").exists() else None,
        native_audit=raw,files=len(files),asset_bytes=sum(f["bytes"] for f in files),per_candidate_fields=["attempts","native_transitions","failed_targets","considered_types","available_types","shared_attack_hits","setup_failure"],
        first_guard_error="Incorrect argument count to Windows QueryInformationJobObject at first completion. KILL_ON_JOB_CLOSE and finally block drained all 3 jobs. Supervisor fixed before native gates. Original shards resumed without reseeding.",
        freeze_first_error="Python 3.10 lacks hashlib.file_digest. Streamed SHA-256 retry verified every frozen asset.",
        natural_diagnostic_retry="A natural-world C carries a whole-run step. Restored battles index from zero. Subtracting the logged entry offset restored the same C and physical tape; history and formal results were unaffected.",
        formal_resume="The optional 80-transition control imported a different evaluate module after path initialization. Explicit dependencies recovered the sealed control and full-world panel. No partial control, changed seed, or alternate alpha entered the results.",
        costs="Block simulation, evaluation, and physical replay worker wall-times are separated. Job CPU includes child tasks. Concurrent jobs overlap. CPU-only; fan acoustics not measured."))
    from report import make,DOC
    make()
    for ref in re.findall(r"\]\(([^)]+)\)",DOC.read_text(encoding="utf8")):assert (DOC.parent/ref).is_file(),ref
    write(OUT/"delivery.json",dict(report_sha256=sha(DOC),seal=sha(OUT/"formal-seal.json"),archive=sha(OUT/"asset-index.json.gz"),closed=time.time(),verified=True))
if __name__=="__main__":finalize()

