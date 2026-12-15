"""Read-only audit of the menu-level ranking channel in the locked transfer test."""
from collections import Counter
from rp_env import *
from rp_run import put
from rp_readback import decode
from rp_model import order


def audit(tag):
    check()
    source=JOB/"audit/holdout.json.gz"
    dataset=read(source)
    cfg=dataset["config"]
    model=decode(cfg["model"])
    assert all(sha(HERE/k)==v for k,v in cfg["code"].items())
    results=[]
    for group in dataset["groups"]:
        if group["arm"]=="A":
            continue
        summary=decode(group["summary"])
        totals={kind:Counter() for kind in ("card","smith")}
        changed=[]
        for info,ref in zip(group["rows"],summary["receipts"],strict=True):
            if not info["inside"] or info["status"] not in ("Victory","Death"):
                continue
            check()
            d=decode(ref)
            assert d["index"]==info["index"] and d["file"]["sha256"]==info["digest"]
            raw=decode(d["file"])
            r=raw["record"]
            rows={v["step"]:v for v in r["world"]["rows"]}
            replies=[t for t in r["model_requests"] if t["step"]>=r["prefix"]]
            seen=reranked=0
            for t in replies:
                row=rows[t["step"]]
                menu=row["ov"]
                kind=menu["kind"]
                if kind not in totals:
                    continue
                original=[c["id"] for c in menu["candidates"]]
                if len(original)<=1:
                    continue
                counts=totals[kind]
                counts["multi_option"]+=1
                root=raw["selected"] if d["index"] and t["step"]==r["prefix"] else None
                ids=root["remaining"] if root else original
                if len(ids)<=1 or not (root or t["reason"] in ("explore","retrieval")):
                    assert not t["ranking"]
                    continue
                counts["requested"]+=1
                ranking=t["ranking"]
                if group["arm"]=="L":
                    expected=order(model,menu,row["ov_pre"]["act"],ids)
                    assert len(expected)==len(ranking)
                    for x,y in zip(expected,ranking):
                        assert x[0]==y[0] and abs(x[1]-y[1])<1e-10 and x[2]==y[2]
                if len(ids)!=len(ranking):
                    counts["unranked"]+=1
                    missing=set(ids)-{q[0] for q in ranking}
                    if any("idx: None" in row["menu"][i] for i in missing):
                        counts["skip_missing"]+=1
                    assert t["reason"]!="retrieval"
                    continue
                scores={i:y for i,y,_ in ranking}
                assert set(scores)==set(ids)
                counts["complete"]+=1
                if max(scores.values())-min(scores.values())<=.035:
                    counts["below_threshold"]+=1
                    assert t["reason"]!="retrieval"
                    continue
                counts["eligible"]+=1
                if t["reason"]!="retrieval":
                    continue
                seen+=1
                counts["used"]+=1
                i,o=t["choice"],t["masked"]
                if i==o:
                    continue
                reranked+=1
                counts["changed"]+=1
                changed.append(dict(kind=kind,index=d["index"],step=t["step"],floor=row["ov_pre"]["floor"],
                    before=row["menu"][o],after=row["menu"][i],delta=scores[i]-scores[o]))
            assert (seen,reranked)==(d["retrieval"],d["reranked"])
        results.append(dict(seed=group["seed"],arm=group["arm"],counts=totals,changes=changed))
        print(group["seed"],group["arm"],len(changed),flush=True)
    print(put(JOB/"diagnostic"/tag/"result.json",dict(source=pin(source),model=cfg["model"],groups=results)))


if __name__=="__main__":
    audit(sys.argv[1])
