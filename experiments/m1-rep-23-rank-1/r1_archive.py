"""Index all retained RANK-1 evidence after the supervised workers drain."""
from argparse import ArgumentParser
from datetime import datetime
from time import perf_counter

from r1_entry import BASE, HERE, LOCAL, POLICY, REPO, ROOT, open_pin, pin, read, save, sha
from r1_native import recovered
from r1_recovery import DIRECTORY, INTERRUPTED, accepted
from rank_inventory import read_gzip


def references(value):
    if isinstance(value,dict):
        if {"path","sha256","bytes"}<=value.keys():
            yield {k:value[k] for k in ("path","sha256","bytes")}
        else:
            for v in value.values():
                yield from references(v)
    elif isinstance(value,(list,tuple)):
        for v in value:
            yield from references(v)


def check_proof(record):
    labeled=read_gzip(record["menu"])
    raw=read_gzip(record["proof"])
    menu=labeled["menu"]
    assert labeled["valid"] and len(raw)==len(labeled["scenarios"])
    count=0
    for condition,r in zip(labeled["scenarios"],raw,strict=True):
        scenario=condition["scenario"]
        assert r["accepted"]==scenario["key"] and scenario in r["schedule"]
        matched,=(a for a in r["attempts"] if a["scenario"]==scenario)
        assert len(condition["options"])==len(matched["options"])==4
        for i,(outcome,proof) in enumerate(zip(condition["options"],matched["options"],strict=True)):
            assert proof["verified"] and proof["seed"]==menu["seed"] and proof["arm"]=="B2-NBC"
            assert proof["entry"]==proof["actual_proof"]["outer_root"]
            assert proof["query"]==dict(act2_standard=menu["act"]==2,prefix=menu["tape"]+[i],
                       enc=scenario["encounter"],hp="full",key=scenario["key"],rep22_progress=True)
            assert outcome["Y"]==(proof["hp"] if proof["win"] else 0) and outcome["h"]==proof["entry"]["entry_hp"]
            count+=1
    assert count==record["retained"]
    return count


def seal():
    launch=read(ROOT/"clock.json")
    policy=sha(POLICY)
    assert launch["base"]==BASE and read(ROOT/"identity.json")["policy"]==policy
    state_path=ROOT/"resume-state.json"
    state=read(state_path if state_path.is_file() else ROOT/"campaign.json")
    assert state["status"] in ("research_complete","unresolved_confirmation","with_unresolved_stage")
    refs={}
    windows={}
    audited={}
    seen=set()

    def add(r):
        assert refs.setdefault(r["path"],r)==r
        return r

    for k in ("clock","identity","campaign"):
        add(pin(ROOT/f"{k}.json"))
        for r in references(read(ROOT/f"{k}.json")):
            add(r)
    if state_path.is_file():
        add(pin(state_path))
        for r in references(state):
            add(r)
    recovery_path=ROOT/DIRECTORY/"recovery.json"
    intake=read(recovery_path) if recovery_path.is_file() else None
    resources=HERE/"resource-ledger.json"
    for folder in sorted(ROOT.iterdir()):
        if not folder.is_dir():
            continue
        receipts=[]
        for path in sorted((folder/"jobs").glob("*.json")):
            r=read(path)
            assert r["active_after"]==0,folder
            receipts.append(dict(receipt=add(pin(path)),log=add(pin(folder/r["log"])),exit=r["exit"],
                                 cpu_s=r["cpu"],wall_s=r["stop"]-r["start"],forced=r["forced"]))
        special=bool(intake and folder.name in (DIRECTORY,INTERRUPTED))
        assert receipts or special, folder
        if special:
            assert not receipts
        files=[]
        for n in ("artifact","config","plan","result","recovery","clock"):
            path=folder/f"{n}.json"
            if path.is_file():
                files.append(add(pin(path)))
                for ref in references(read(path)):
                    add(ref)
        progress=folder/"progress"
        if progress.is_dir():
            for path in progress.glob("*.json"):
                add(pin(path))
                for ref in references(read(path)):
                    add(ref)
        if progress.is_dir() and (folder/"config.json").is_file():
            config=read(folder/"config.json")
            plan=read(open_pin(config["plan"]))
            if folder.name==INTERRUPTED and intake:
                complete={(r["role"],r["index"]):r for r in accepted(ROOT/DIRECTORY,config["plan"])}
            else:
                complete=recovered(config["plan"],plan["sources"],[folder.name])
            for r in complete.values():
                add(r["proof"])
                add(r["menu"])
            for role in sorted({r["role"] for r in complete.values()}):
                candidates=sorted((r for r in complete.values() if r["role"]==role),key=lambda z:z["index"])
                for row in (candidates[0],candidates[-1]):
                    if row["menu"]["sha256"] in seen:
                        continue
                    seen.add(row["menu"]["sha256"])
                    number=check_proof(row)
                    audited[f"{folder.name}/{role}/{row['index']}"]=number
            # Also index candidates staged before the parent could acknowledge them.
            for role in config["roles"]:
                for dirname in ("menus","proofs"):
                    for path in (folder/role/dirname).glob("*.json.gz"):
                        rel=path.relative_to(ROOT.parents[1]).as_posix()
                        if rel not in refs:
                            add(pin(path))
        if (folder/"progress.md").is_file():
            files.append(add(pin(folder/"progress.md")))
        windows[folder.name]=dict(jobs=receipts,manifests=files)
        if special:
            windows[folder.name]["receipt_status"]=("interrupted_before_exit_receipt" if folder.name==INTERRUPTED
                                                   else "offline_recovery_intake")
    index=HERE/"external-index.json.gz"
    save(index,[refs[k] for k in sorted(refs)])
    dest=HERE/"archive.json"
    save(dest,dict(base=BASE,policy=policy,clock=launch,state=state["status"],sealed_at=datetime.now(LOCAL).isoformat(),
          parent_archive=sha(HERE.with_name("m1-rep-23-rank-0.2")/"archive.json"),
          windows=windows,detailed_proof_audit=audited,index=dict(sha256=sha(index),entries=len(refs)),
          resource_ledger_sha256=sha(resources) if resources.is_file() else None,
          results_status=state.get("reason",state.get("error"))))
    print("archive",len(refs),"detailed proof entries",len(audited),sum(audited.values()),flush=True)


def verify(full):
    archive=read(HERE/"archive.json")
    index=HERE/"external-index.json.gz"
    refs=read(index)
    assert archive["base"]==BASE and archive["policy"]==sha(POLICY)
    assert archive["parent_archive"]==sha(HERE.with_name("m1-rep-23-rank-0.2")/"archive.json")
    assert archive["index"]==dict(sha256=sha(index),entries=len(refs))
    if archive.get("resource_ledger_sha256"):
        assert archive["resource_ledger_sha256"]==sha(HERE/"resource-ledger.json")
    assert len({r["path"] for r in refs})==len(refs)
    for r in refs:
        if full or not ("/menus/" in r["path"] or "/proofs/" in r["path"] or "/worlds/" in r["path"]):
            open_pin(r)
        else:
            from r1_entry import ASSET
            assert (ASSET/r["path"]).stat().st_size==r["bytes"],r["path"]
    print("verified",len(refs),"full_hashes",full,flush=True)


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true")
    cli.add_argument("--full-hashes",action="store_true")
    args=cli.parse_args()
    start=perf_counter()
    if args.verify:
        verify(args.full_hashes)
    else:
        assert not args.full_hashes
        seal()
    print("archive seconds",round(perf_counter()-start,2),flush=True)


if __name__=="__main__":
    main()
