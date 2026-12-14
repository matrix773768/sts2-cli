"""Validate sealed packets against audits and count actual work, including unresolved FULL."""
from os1_run import *
from os1_audit import load
from os1_policy import cards
from collections import Counter


def examine(name):
    f=home(name)
    out=JOB/"inventory"/(name+".json")
    if out.exists():
        previous=read(out)
        open_pin(previous['audit'])
        open_pin(previous['receipts'])
        return previous
    af=JOB/"audits"/(name+".json.gz")
    audit=read(af)
    assert audit["name"]==name and open_pin(audit["plan"])==f/"plan.json" and open_pin(audit["result"])==f/"result.json"
    plan=read(f/"plan.json")
    result=read(f/"result.json")
    if plan["spec"]["model"]:
        open_pin(plan["spec"]["model"])
    assert [r["seed"] for r in audit["rows"]]==plan["seeds"]
    assert len(set(plan["seeds"]))==len(plan["seeds"])==result["families"]
    assert not list(f.glob("*.failure.json")) and not list(f.glob("*.writing"))
    receipt_hashes=[]
    counts=Counter()
    status=Counter()
    unresolved=[]
    changes=Counter()
    for i,row in enumerate(audit["rows"]):
        if i%256==0:
            active()
        seed=row["seed"]
        w,gate,r=load(name,seed)
        assert r['spec']==plan["spec"] and gate==plan["gates"].get(str(seed))
        assert w["full"]==row["full"] and w["resolved"]==row["ok"]
        assert r["file"]["sha256"]==row["fingerprint"] and r["status"]==row["status"]
        receipt_hashes.append([seed,sha256((f/f"{seed}.receipt.json").read_bytes()).hexdigest(),row["fingerprint"]])
        status[r["status"]]+=1
        counts.update(physical=1,full=int(w["full"]),effective=int(row["ok"]),packet_bytes=r["file"]["bytes"])
        if not row["ok"]:
            unresolved.append([seed,r["status"]])
        if not w["full"]:
            q=read(open_pin(w["quarantine"]))
            assert not row["ok"] and len(q['traces'])==2 and q["seed"]==seed and q["spec"]==plan["spec"]
            counts["quarantine_attempts"]+=len(q["traces"])
            continue
        proof=w["verified"]
        assert proof["digest"]==r["digest"]
        met=w['metrics_search']
        rejections=Counter(t[0] for t in proof["rejected"])
        for kind in ("b","c"):
            k=kind+"_receipts"
            short=proof["tapes"][k]
            n=sum(len(t[2]) for t in short)
            assert n==proof["counts"].get(kind+"_passed",0)
            if met is not None:
                assert n==met.get(kind+"_verified",0) and n+rejections[k]==met.get(kind+"_samples",0)
            else:
                assert not row["ok"] and row["status"]=="ActionLimit"
                assert n+rejections[k]==proof["counts"].get(kind+"_submitted",0)
            counts[kind+"_verified"]+=n
            counts[kind+"_rejected"]+=rejections[k]
        if met is not None:
            counts.update({k:met.get(k,0) for k in ('roots','transitions','b_transitions','c_transitions')})
        else:
            counts["without_search_metrics"]+=1
        counts.update(tape=len(w["tape"]),fights=w["fights"],menu=len(w["menus"]),
                      supported=sum(cards(m) is not None for m in w["menus"]))
        if row["ok"]:
            assert row["tape"]==sig(w["tape"]) and w["metrics"]["clear2"]==row["win"]
            counts.update(wins=row["win"],act1=row["act1"],reach=row["reach"],changed=int(row['overrides']>0),
                          overrides=row['overrides'])
            changes.update(row["shift"])
    for k in ("full","effective"):
        assert counts[k]==result[k]
    assert counts["packet_bytes"]==result["bytes"] and status==result["status"]
    frozen=out.with_suffix(".receipts.json.gz")
    fixed(frozen,receipt_hashes)
    summary=dict(panel=name,audit=pin(af),receipts=pin(frozen),assigned=plan["assigned"],counts=counts,
        changes=changes,unresolved=unresolved,status=status,wall=result["wall_s"],proof=result["proof_s"])
    fixed(out,summary)
    print(name,counts['physical'],counts['full'],counts['effective'],flush=True)
    return summary


if __name__=="__main__":
    active()
    for path in sorted(JOB.glob("panels/*/result.json")):
        name=path.parent.name
        if not sys.argv[1:] or name.split("-")[0] in sys.argv[1:]:
            examine(name)
