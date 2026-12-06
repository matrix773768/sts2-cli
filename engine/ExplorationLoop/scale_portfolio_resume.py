"""Prepare an authorized continuation in a new run directory without replaying labels."""
import os
from pathlib import Path
import shutil

from scale_portfolio_paths import ASSET, EXP, OUT, RAW, checked, pin, read, save

BASE=EXP/"m1-rep-15-portfolio-2b"
BASE_RAW=ASSET/"experiment-logs/rep15-portfolio-2b/first"
REGISTRY=("source-contract.json","source-index.json","root-options.json","root-plan.json",
          "capacity.json","policy-plan.json","public-gate.json","historic-parity.json")


def prepare():
    assert OUT!=BASE and not (OUT/"archive.json").exists()
    prior=read(BASE/"resume-index.json")
    assert read(BASE/"archive.json")["verified"]==prior["accepted_labels"]
    for name in REGISTRY:
        old=BASE/name
        target=OUT/name
        if target.exists():
            assert target.read_bytes()==old.read_bytes(),target
        else:
            shutil.copyfile(old,target)
    imported=[]
    for ref in prior["reusable_files"]:
        src,_=checked(ref)
        relative=src.relative_to(BASE_RAW)
        assert relative.parts[0]=="conditions" and len(relative.parts)==4
        target=RAW/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            try:
                os.link(src,target)
            except OSError:
                scratch=target.with_suffix(".incoming")
                shutil.copyfile(src,scratch)
                scratch.replace(target)
        actual=pin(target)
        assert all(actual[k]==ref[k] for k in ("bytes","sha256")),target
        imported.append(actual)
    save(OUT/"resume-setup.json",dict(origin=BASE.name,files=imported,restored_shards=len(imported),
         previous_accepted=prior["accepted_labels"],skipped_nonreusable_shards=prior["nonreusable_shards"]))
    print(len(imported),"verified existing shards available to the resumed runner",flush=True)


def build_index():
    import gzip
    import json
    from collections import Counter
    from scale_portfolio_paths import DRAWS, NAMES
    from scale_portfolio_run import BLOCK

    roots=read(OUT/"root-plan.json")["roots"]
    ledger=read(OUT/"replay-index.json")
    refs={r["path"]:r for r in ledger["files"]}
    reusable=[]
    rejected=[]
    pending=[]
    counts={}
    for root in roots:
        totals=Counter()
        for policy in NAMES:
            for phase in ("A","B"):
                for start in range(0,DRAWS,BLOCK):
                    path=(RAW/"conditions"/str(root["seed"])/policy/f"{phase}-{start:02}.json.gz").relative_to(ASSET).as_posix()
                    ref=refs.get(path)
                    if ref is None:
                        pending.append(path)
                        totals["missing_shards"]+=1
                        continue
                    if ledger["revalidated"]!=ledger["attempted"]:
                        rows=json.loads(gzip.decompress((ASSET/path).read_bytes()))["rows"]
                        if not all(row["verified"] for row in rows):
                            rejected.append(ref)
                            totals["nonreusable_shards"]+=1
                            continue
                    reusable.append(ref)
                    totals["verified_shards"]+=1
        counts[root["id"]]=dict(totals)
    assert len(reusable)+len(rejected)==len(refs)
    save(OUT/"resume-index.json",dict(stage="64-root interim diagnostic",accepted_labels=ledger["revalidated"],
         planned_labels=ledger["planned"],reusable_files=reusable,nonreusable_shards=rejected,
         pending_shards=pending,by_root=counts,source_roster="root-plan.json",policy="policy-plan.json"))
    print(len(reusable),"reusable shards;",len(pending),"not yet present;",len(rejected),"require independent retry",flush=True)


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--index"]:
        build_index()
    else:
        assert len(sys.argv)==1
        prepare()
