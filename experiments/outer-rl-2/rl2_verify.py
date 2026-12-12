"""Independent read-only recovery checks; suitable also after archival."""
from hashlib import sha256
import gzip
import sys
from time import perf_counter
import orjson
from rl2_env import JOB,HERE,ASSET,read,save,open_pin,pin,verify_backend


def extract(name,seed):
    receipt=read(JOB/"panels"/name/f"{seed}.receipt.json")
    bundle=orjson.loads(gzip.decompress(open_pin(receipt["file"]).read_bytes()))
    assert bundle["seed"]==seed and bundle["spec"]==receipt["spec"]
    return bundle["worlds"][0]


def run():
    verify_backend()
    from rl2_rollout import initialize,decide
    import rl2_rollout
    from rl2_replication import flat
    started=perf_counter()
    tested={}
    panel=JOB/"panels"
    for name in ["sample-"+a for a in ["A0","B0","A","B","C","D"]]+["det-camp","rep0-flatA","rep1-flatD"]:
        plan=read(panel/name/"plan.json")
        initialize(plan["spec"])
        invoke=flat if "flat" in name else decide
        total=0
        for seed in plan["seeds"][::32]:
            row=extract(name,seed)
            if not row["resolved"]:
                continue
            rl2_rollout.current_seed=seed
            for req,d in zip(row["menus"],row["decisions"],strict=True):
                a,r=invoke(req,rl2_rollout.native.POLICY,None)
                assert r==d and row["tape"][d["step"]]==a
                total+=1
        tested[name]=total
    digest=sha256()
    plan=read(panel/"det-legacy"/"plan.json")
    counts=0
    for seed in plan["seeds"]:
        ref=extract("det-legacy",seed)
        for arm in "ABCD":
            d=extract("det-"+arm,seed)
            for key in ("status","tape","metrics","ordinary","deck","choices","relics","ledger"):
                assert d[key]==ref[key],(seed,arm,key)
            assert d["verified"]["tapes"]==ref["verified"]["tapes"]
            counts+=1
        digest.update(orjson.dumps([ref["seed"],ref["tape"],ref["verified"]["tapes"]]))
    return dict(policies=tested,deterministic_equal=counts,physical_hash=digest.hexdigest(),wall=perf_counter()-started)


def verify_ancestors(panels):
    """Compare actual 32-bit game seeds, including all accepted long-term menus."""
    from collections import Counter
    coverage=read(HERE/"profile-coverage.json")
    cells=read(open_pin(coverage["cells"]))
    domains={}
    for name,rows in cells.items():
        ancestors={r["menu"]["seed"]%2**32 for r in rows}
        assert len(ancestors)==coverage["splits"][name]["ancestors"]
        domains["profile-"+name]=ancestors
    for name,source in read(HERE/"long-data.json")["sources"].items():
        rows=read(open_pin(source["file"]))["rows"]
        domains.setdefault("long-"+name.split("-")[0],set()).update(r["seed"]%2**32 for r in rows)
    for name,panel in panels.items():
        if name.startswith(("perf-","pilot-")):
            continue
        group=name.split("-")[0]
        if group=="train":
            group+=name[-1]
        elif group=="extra":
            group="rep"+name[-1]
        seeds={s%2**32 for s in range(panel["first"],panel["last"]+1)}
        assert seeds==domains.setdefault(group,seeds)
    assert sum(map(len,domains.values()))==len(set().union(*domains.values()))
    cross=read(open_pin(read(HERE/"profile-cross-plan.json")["panel"]))
    chosen=Counter(r["menu"]["seed"] for r in cross["cases"])
    assert len(chosen)==64 and set(chosen.values())=={160} and set(chosen)<=domains["rep0"]|domains["rep1"]
    print("disjoint ancestor domains", {k:len(v) for k,v in domains.items()})


def verify_sources(archive,files):
    """Rehash every stored byte and reconcile the full population from source records."""
    from collections import Counter, defaultdict
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import PurePosixPath

    panels=read(HERE/"panels.json")
    verify_ancestors(panels)
    index={r["path"]:r for r in files}
    assert len(index)==len(files)
    def unpack(ref):
        path=PurePosixPath(ref["path"]).relative_to(archive["root"])
        assert ".." not in path.parts
        raw=(JOB/path).read_bytes()
        assert len(raw)==ref["bytes"] and sha256(raw).hexdigest()==ref["sha256"],path
        if len(path.parts)!=3:
            return
        root,group,name=path.parts
        if root=="panels" and name.endswith(".receipt.json"):
            r=orjson.loads(raw)
            assert r["spec"]==panels[group]["spec"] and name==f'{r["seed"]}.receipt.json'
            assert r["file"]==index[ref["path"].replace(".receipt.json",".json.gz")]
            return "receipt",group,r["seed"],r["status"][0],r["full"],r["effective"]
        if root=="panels" and name.endswith(".json.gz") and name.split(".")[0].isdigit():
            bundle=orjson.loads(gzip.decompress(raw))
            w,=bundle["worlds"]
            assert bundle["spec"]==panels[group]["spec"] and bundle["seed"]==w["seed"]==int(name.split(".")[0])
            return "world",group,w["seed"],w["status"],int(w["full"]),int(w["resolved"])
        if root=="queries" and name.startswith("lane-") and name.endswith(".jsonl"):
            paths=[]
            for line in raw.splitlines():
                record=orjson.loads(line)["file"]
                assert record==index[record["path"]]
                paths.append(record["path"])
            return "query",group,paths
        if root=="queries" and name.startswith("p") and name.endswith(".json.gz") and name[1:3].isdigit():
            proof=orjson.loads(gzip.decompress(raw))["proof"]
            assert proof["verified"] and not proof["invalid"],path
            return "proof",group,[ref["path"]]

    records={k:defaultdict(Counter) for k in ("world","receipt","query","proof")}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for start in range(0,len(files),2048):
            for result in pool.map(unpack,files[start:start+2048]):
                if result:
                    kind,group,*values=result
                    records[kind][group].update(values[0] if kind in ("query","proof") else [tuple(values)])
            if start%20480==0:
                print("checked",min(len(files),start+2048),flush=True)
    assert records["world"]==records["receipt"] and set(records["world"])==set(panels)
    for name,panel in panels.items():
        rows=records["world"][name]
        assert len(rows)==sum(rows.values())==panel["result"]["families"]
        assert sorted(r[0] for r in rows)==list(range(panel["first"],panel["last"]+1))
        assert Counter(r[1] for r in rows)==panel["result"]["status"]
        for i,k in [(2,"full"),(3,"effective")]:
            assert sum(r[i] for r in rows)==panel["result"][k]
    assert set(records["proof"])<=set(archive["queries"]) and set(records["query"])<=set(archive["queries"])
    for name,n in archive["queries"].items():
        paths=records["query"][name]
        assert paths==records["proof"][name] and len(paths)==sum(paths.values())==n
    print("all source bytes, receipts, worlds and query proofs reconciled",
          sum(map(len,records["world"].values())),sum(archive["queries"].values()))


def verify():
    archive=read(HERE/"archive.json")
    assert sha256((HERE/"rl2_reward.py").read_bytes()).hexdigest()==read(HERE/"dose.json")["reward_source"]
    verify_backend()
    path=HERE/"external-index.json.gz"
    assert sha256(path.read_bytes()).hexdigest()==archive["index_sha256"]
    files=orjson.loads(gzip.decompress(path.read_bytes()))
    assert len(files)==archive["file_count"] and sum(r["bytes"] for r in files)==archive["stable_bytes"]
    assert all(r["active_after"]==0 for r in archive["jobs"])
    for ref in files[::499]:
        open_pin(ref)
    for p in ("speed-history.json","profile/cross.json","replication/paired.json","long/results.json",
              "camp-extra/results.json","deploy/live-result.json","stage/sample-results.json","witness.json"):
        assert read(JOB/p)==read(HERE/p.replace("/","-"))
    print("index, summaries, jobs and sampled source hashes OK",len(files))
    if "--all" in sys.argv:
        verify_sources(archive,files)


if __name__=="__main__":
    if "--index" in sys.argv:
        verify()
    else:
        result=run()
        print(result)
        if "--record" in sys.argv:
            save(JOB/"recovery.json",result)
        else:
            expected=read(HERE/"recovery.json")
            assert all(result[k]==expected[k] for k in ("policies","deterministic_equal","physical_hash"))
