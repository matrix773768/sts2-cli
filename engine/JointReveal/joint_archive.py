"""Validate process-tree, source and checkpoint receipts before committing."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from time import time

from joint_paths import ARMS,HERE,OUT,RAW,REPO,SEARCH1,SEARCH2,SEARCH21,cutoff,open_pin,pin,read,save,sha
from general_paths import HARD

CONTRACT=REPO/"docs/m1-rep-13-search-3-contract.md"
REPORT=REPO/"docs/m1-rep-13-search-3-results.md"


def asset_refs(items):
    appeared={}
    def visit(x):
        if isinstance(x,dict):
            if isinstance(x.get("path"),str) and isinstance(x.get("sha256"),str):
                path=x["path"]
                assert path not in appeared or appeared[path]["sha256"]==x["sha256"]
                appeared[path]=x
            else:
                for v in x.values():visit(v)
        elif isinstance(x,list):
            for v in x:visit(v)
    for t in items:visit(t)
    return appeared


def source_proofs():
    audit=read(OUT/"data-audit.json")
    proof=read(open_pin(audit["chosen"]))
    c=read(OUT/"feature-index.json")
    for name,src in c["format"].items():assert sha(HERE/name)==src
    train={int(r["id"].split(":")[0]) for r in proof["roots"] if r["split"]=="train"}
    dev={int(r["id"].split(":")[0]) for r in proof["roots"] if r["split"]=="dev"}
    opened={a["job"]["seed"] for name in ("panel.json","natural-panel.json")
            for group in read(HARD/name)["panels"].values() for a in group}
    opened.update(r["seed"] for r in read(SEARCH1/"feature-index.json")["groups"] if r["split"]=="dev")
    opened.update(r["seed"] for r in read(SEARCH21/"panel-design.json")["roots"])
    assert train.isdisjoint(dev) and train.isdisjoint(opened)
    return proof,dict(train=len(train),dev=len(dev),opened=len(opened),overlap=0)


def status_checks():
    s=read(OUT/"fit.json")
    assert s["steps"]>0 and set(s["restoration"])==set(ARMS)
    assert all(v["matched"] for v in s["restoration"].values())
    assert all(set(x)==set(ARMS) for x in s["points"].values())
    b=read(OUT/"battle.json")
    complete={}
    for arm,q in b["arms"].items():
        complete[arm]={}
        for panel,v in q["panels"].items():
            if arm in ("J-B",*ARMS):
                assert v["verified"]==v["planned"]
            complete[arm][panel]=v["verified"]
    assert all(k in complete for k in ("J-B",*ARMS))
    return dict(steps=s["steps"],panels=complete,narrow=b["r_qualified"])


def run():
    assert time()<cutoff("deadline")
    provenance,split=source_proofs()
    done=status_checks()
    jobs={p.name:read(p) for p in sorted((OUT/"jobs").glob("*.json"))}
    assert all(z["active_after"]==0 for z in jobs.values())
    successful={z["module"] for z in jobs.values() if z["exit"]==0}
    assert successful=={"joint_audit","joint_cache","joint_gate","joint_fit","joint_eval","joint_battle","joint_cost"}
    doc=[p for p in sorted(OUT.iterdir()) if p.is_file() and p.name not in ("assets.json","archive.json")]
    refs=asset_refs([*[read(p) for p in doc if p.suffix==".json"],provenance,
                    [pin(RAW/z["log"]) for z in jobs.values()]])
    def verify(z):
        assert time()<cutoff("deadline")
        return open_pin(z)
    with ThreadPoolExecutor(6) as pool:
        assets=sum(1 for _ in pool.map(verify,refs.values()))
    finish=datetime.now().astimezone().isoformat()
    old={key:sha(q/"archive.json") for key,q in (("SEARCH1",SEARCH1),("SEARCH2",SEARCH2),("SEARCH2.1",SEARCH21))}
    fd=OUT/"assets.json"
    save(fd,dict(external=[refs[k] for k in sorted(refs)],source_archives=old))
    save(OUT/"archive.json",dict(elapsed=time()-cutoff("start"),finish=finish,
         reports={CONTRACT.name:sha(CONTRACT),REPORT.name:sha(REPORT)},split=split,result=done,
         jobs={k:sha(OUT/"jobs"/k) for k in jobs},failed_attempts=[k for k,z in jobs.items() if z["exit"]!=0],
         active=sum(z["active_after"] for z in jobs.values()),assets_verified=assets,
         ledgers={p.name:sha(p) for p in [*doc,fd]}))
    print("archive",assets,"assets",len(jobs),"Windows Jobs",done,flush=True)


if __name__=="__main__":run()
