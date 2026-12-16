"""Build compact content indexes. Does not publish any absolute machine paths."""
from rp_tables5 import *
from rp_pick5 import RULE,SLATES
from rp_expand5 import FUTURE,LOCKED,assignment
from rp_proof5 import INDEX

FIRST=["standard","development","held_refresh","reserve","tactical","target"]


def fold_check():
    protocol=read(RULE)
    for file,h in protocol["source"].items():
        assert sha(HERE/file)==h
    frozen=read(JOB/"learn/complete.json.gz")
    assert pin(RULE)==frozen["source"]==read(SLATES)["rules"]
    domains=read(FUTURE)
    assert pin(RULE)==domains["rules"]
    seeds=protocol["seeds"]
    assert len(seeds)==len(set(seeds))==25
    assert not set(seeds)&{1813772708,1813446130,2041022406,1920416960,1921423620,1926197246}
    pools=domains["prior"]+sum(domains["domains"].values(),[])
    for k in ("seed","master","low32","canon"):
        assert len(set(t[k] for t in pools))==len(pools)
    rows=[]
    for seed,d in zip([*seeds,None],frozen["models"],strict=True):
        gate(76000000,False)
        m=read_ref(d)
        assert m["held"]==seed and set(m["donors"])==set(seeds)-{seed}
        assert set(m["weights"])==({"joint","single"} if seed is not None else {"joint"})
        assert all(len(v)==3 for v in m["weights"].values())
        prior=m["previous"]
        if seed is not None:
            assert prior and seed not in prior["donors"]
            open_pin(prior["weights"])
        rows.append(dict(held=seed if seed is not None else "full",donors=m["donors"],
                    previous_donors=prior["donors"] if prior else [],rp4=prior["weights"]["sha256"] if prior else None,
                    heads=sorted(m["weights"]),sha256=d["sha256"],size=d["bytes"],file=d["path"]))
    table("evidence/models",rows)
    print("models",len(rows),rows[-1]["sha256"],flush=True)


def evidence(scopes):
    records=[]
    refs={}
    for region in ("stage2","stage5a","stage5b","stage5q"):
        for k,v in read(JOB/region/"backend.json").items():
            if k in ("collector","proof3"):
                open_pin(v)
                refs[v["path"]]=v
    for scope in scopes:
        addr=INDEX/(scope+".json.gz")
        doc=read(addr)
        h=pin(addr)
        refs[h["path"]]=h
        for v in doc["pins"]:
            open_pin(v)
            refs[v["path"]]=v
        for label,q in sorted(doc["groups"].items()):
            for k in "bc":
                assert q.get(k+"_samples",0)==q.get(k+"_full",0)+q.get(k+"_rejected",0)
            row={k:q.get(k,0) for k in ("n","fights","first","victory","b_samples","b_full","b_rejected",
                 "c_samples","c_full","c_rejected","transitions","stored","play","proof","unresolved","excess","attempts",
                 "collector_rejected","unsplit_cpu")}
            # An archive with no original victory has no cold records. Preserve
            # that zero count without inventing an average or a missing game.
            assert row["n"]>0 or (label.endswith("-cold") and not q)
            row.update(scope=label,source=h["sha256"],bytes_mean=row["stored"]/row["n"] if row["n"] else None,
                       cpu_per_valid=(row["play"]+row["proof"])/row["n"] if row["n"] else None)
            records.append(row)
    return records,refs


def verify(all_done):
    gate(280000000,False)
    sealed()
    fold_check()
    scopes=FIRST.copy()
    extra=[]
    if all_done:
        scopes.extend(["fixed","growth","companion"])
        extra.append("study/*/*/*/faults/*.json")
        if LOCKED.exists():
            assert assignment()["decision"]==sha(RESULTS/"selection/gate.json")
            scopes.append("future")
            extra.extend(["future/*.gz","future/*/*.gz"])
        extra.extend(["growth/readout.json.gz","growth/*/*.gz","fixed/*/*.gz","study/*/plan.json"])
    records,refs=evidence(scopes)
    for pattern in ["limits.json","start.json","warning.json","stage*/backend.json","pilot/engineering.json",
            "pilot/*/accept.json.gz","pilot/*/complete.json.gz","pilot/*/plan.json","population/index.json",
            "history/*.gz","design/*.*","batches/*-plan.json","learn/*.gz","learn/models/*.gz","forecast/*.json",
            "fixed/slates.json.gz","growth/all.json.gz","growth/roster.json.gz","reserve/control.json.gz",
            "issues/*.gz","failures/*.gz","inventory/complete.json","storage/*.gz","storage/local.csv",*extra]:
        for p in sorted(JOB.glob(pattern)):
            info=pin(p)
            refs[info["path"]]=info
    assert all(":" not in k and not k.startswith(("/", "\\")) and ".." not in Path(k).parts for k in refs)
    print("physical",[(r["scope"],r["n"]) for r in records],"hashes",len(refs),flush=True)
    if all_done:
        table("evidence/physical",records)
        small("evidence/index.json",dict(base=HEAD,contract=sha(CONTRACT),sources=refs,scopes=scopes,
                        t0=START.isoformat(),deadline=END.isoformat(),registry=pin(FUTURE),full=pin(JOB/"learn/models/None.json.gz")))


if __name__=="__main__":
    assert sys.argv[1] in ("pilot","complete")
    verify(sys.argv[1]=="complete")
