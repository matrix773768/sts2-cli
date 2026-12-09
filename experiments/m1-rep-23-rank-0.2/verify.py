"""Audit every executed key and archive the isolated RANK-0.2 stages."""
from argparse import ArgumentParser
from collections import Counter
from datetime import datetime, timedelta, timezone
from time import perf_counter

from run import BASE, HERE, POLICY, ROOT, open_pin, pin, read, save, sha
from rank_inventory import read_gzip


def references(value):
    if isinstance(value, dict):
        if {"path","sha256","bytes"} <= value.keys():
            yield {k:value[k] for k in ("path","sha256","bytes")}
        else:
            for child in value.values():
                yield from references(child)
    elif isinstance(value, (tuple,list)):
        for child in value:
            yield from references(child)


def audit_stage(path, *, probe=False):
    manifest = read(path)
    assert manifest["passed"] and bool(manifest["phase"]=="pilot")==probe
    plan = read(open_pin(manifest["plan"]))
    verify = Counter()
    for r in manifest["records"]:
        root = plan["roots"][r["index"]]
        menu = root["menu"]
        proofs, labels, snapshots = (read_gzip(r["files"][name])
                                    for name in ("proofs","labels","openings"))
        assert len(root[manifest["phase"]])==len(proofs)==len(labels)==len(snapshots[0]["rows"])
        local = Counter()
        skip = menu["cards"].index(None)
        for index,(block,row,compact) in enumerate(zip(root[manifest["phase"]],proofs,labels,strict=True)):
            assert block==row["block"]==compact["block"] and row["chosen"]==compact["chosen"]
            mapping = compact["mapping"]
            width = len(block["keys"])
            assert sorted(mapping)==list(range(width))
            assert compact["optimum"]==sum(compact["score"][i][j] for i,j in enumerate(mapping))
            assert compact["optimum"] >= sum(compact["score"][i][i] for i in range(width))
            i=block["slot"]
            assert row["chosen"] == dict(native=[i]*4,coupled=[i if c==skip else mapping[i] for c in range(4)])
            local["blocks"]+=1
            seen={}
            for arm in ("native","coupled"):
                for c,j in enumerate(row["chosen"][arm]):
                    evidence=row["arms"][arm][c]
                    result=compact["arms"][arm][c]
                    key=block["keys"][j]
                    assert evidence["verified"] and evidence["seed"]==menu["seed"] and evidence["arm"]=="B2-NBC"
                    assert evidence["entry"]==evidence["actual_proof"]["outer_root"]
                    assert evidence["query"]==dict(act2_standard=menu["act"]==2,prefix=menu["tape"]+[c],
                         enc=block["enc"],hp="full",key=key,rep22_progress=True)
                    assert evidence["entry"]["initial"]["board"]["hand"]==snapshots[c]["rows"][index][j]["initial"]
                    assert (evidence["entry"]["entry_hp"],evidence["entry"]["room"])==(result["h"],block["room"])
                    assert result["death"]==int(not evidence["win"])
                    assert result["L"]==result["h"]-result["Y"] and result["Y"]==(evidence["hp"] if evidence["win"] else 0)
                    if (c,j) in seen:
                        assert seen[c,j]==evidence
                        local["shared"]+=1
                    else:
                        local["FULL"]+=1
                        local["short_proofs"]+=result["short_verified"]
                        seen[c,j]=evidence
                    local["logical"]+=1
        assert all(r["counts"].get(k,0)==local[k] for k in ("FULL","shared"))
        verify.update(local)
    assert verify["FULL"]==manifest["counts"]["FULL"]
    return dict(verify)


def verify_reference(path):
    manifest=read(path)
    assert manifest["passed"]
    roots={r["index"]:r for r in read(open_pin(manifest["plan"]))["roots"]}
    count=0
    for rec in manifest["records"]:
        root=roots[rec["index"]]
        menu=root["menu"]
        rows,proofs=(read_gzip(rec[k]) for k in ("labels","proof"))
        for expected,row,full in zip(root["reference"],rows,proofs,strict=True):
            assert expected==row["scenario"]==full["scenario"]
            for i,(compact,evidence) in enumerate(zip(row["options"],full["options"],strict=True)):
                assert evidence["verified"] and evidence["arm"]=="B2-NBC" and evidence["seed"]==menu["seed"]
                assert evidence["entry"]==evidence["actual_proof"]["outer_root"]
                assert evidence["query"]==dict(act2_standard=menu["act"]==2,prefix=menu["tape"]+[i],
                   enc=expected["encounter"],hp="full",key=expected["key"],rep22_progress=True)
                assert compact["Y"]==(evidence["hp"] if evidence["win"] else 0)
                count+=1
    assert count==manifest["counts"]["FULL"]
    return dict(FULL=count)


def seal(names, pilot, formal, reference):
    windows, assets = {}, {}
    for name in names:
        folder=ROOT/name
        jobs=[]
        for job in sorted((folder/"jobs").glob("*.json")):
            receipt=read(job)
            assert receipt["active_after"]==0
            jobs.append(dict(receipt=pin(job),log=pin(folder/receipt["log"]),cpu_s=receipt["cpu"],
                wall_s=receipt["stop"]-receipt["start"],exit=receipt["exit"],forced=receipt["forced"]))
        assert jobs, folder
        files=[pin(folder/file) for file in ("artifact.json","plan.json","result.json") if (folder/file).is_file()]
        files.extend(pin(schedule) for schedule in sorted(folder.glob("repair-*.json")))
        for file in files:
            for ref in references(read(open_pin(file))):
                assert assets.setdefault(ref["path"],ref)==ref
        windows[name]=dict(jobs=jobs,files=files)
    for ref in references(windows):
        assert assets.setdefault(ref["path"],ref)==ref
    audited=dict(pilot=audit_stage(ROOT/pilot/"result.json",probe=True),
                 formal=audit_stage(ROOT/formal/"result.json"))
    if reference:
        audited["reference"]=verify_reference(ROOT/reference/"result.json")
    index=HERE/"external-index.json"
    save(index,[assets[k] for k in sorted(assets)])
    archive=HERE/"archive.json"
    save(archive,dict(base=BASE,policy=sha(POLICY),source=sha(HERE.with_name("m1-rep-23-rank-0.1")/"archive.json"),
         sealed_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
         windows=windows,audited=audited, index=dict(sha256=sha(index),count=len(assets)),
         pilot=pilot,formal=formal))
    return audited


def verify():
    index=HERE/"external-index.json"
    archive=read(HERE/"archive.json")
    refs=read(index)
    assert archive["base"]==BASE and archive["policy"]==sha(POLICY)
    assert archive["source"]==sha(HERE.with_name("m1-rep-23-rank-0.1")/"archive.json")
    assert archive["index"]==dict(sha256=sha(index),count=len(refs))
    assert len({r["path"] for r in refs})==len(refs)
    for r in refs:
        open_pin(r)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--pilot")
    parser.add_argument("--formal")
    parser.add_argument("--reference")
    parser.add_argument("--windows",nargs="+")
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    begin=perf_counter()
    if args.verify:
        verify()
    else:
        assert args.pilot and args.formal and args.windows
        print(seal(args.windows,args.pilot,args.formal,args.reference))
    print("archive verified",round(perf_counter()-begin,2),flush=True)


if __name__=="__main__":
    main()
