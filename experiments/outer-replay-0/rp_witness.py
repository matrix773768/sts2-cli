"""Cold replay with all combat searches enabled, no forced prefix and no Oracle."""
from rp_run import *
from rp_readback import decode
from rp_archive import group
from rp_lab import receipt
from collections import Counter


def deck(st):
    return Counter((c["kind"]+"+"*min(4,c["level"])) for c in st["deck"])


def trace(w):
    path=[]
    for row in w["rows"]:
        before,after=row["ov_pre"],row["ov_post"]
        c0,c1=deck(before),deck(after)
        e0,e1=Counter(t[0] for t in before["relics"]),Counter(t[0] for t in after["relics"])
        path.append(dict(t=row["step"],act=before["act"],floor=before["floor"],kind=row["ov"]["kind"],
            action=row["menu"][row["action"]],changed=row["ov"]["base"]!=row["action"],
            hp=[before["hp"],after["hp"]],gold=[before["gold"],after["gold"]],
            add=sorted((c1-c0).elements()),remove=sorted((c0-c1).elements()),
            relic=sorted((e1-e0).elements()),lost=sorted((e0-e1).elements())))
    return path


def rerun(lab,h,ref,out):
    d=decode(ref)
    raw=decode(d["file"])
    old=raw["record"]["world"]
    def decide(req):
        i=old["tape"][req["step"]]
        assert req["preview"] is None
        return receipt(req,i,reason="fixed witness")
    r=lab.play(d["seed"],decide)
    w=r["world"]
    assert r["verified"] and r["prefix"]==0
    for k in ("tape","steps","status","ov_end","ov_fights","settled","act2_milestones"):
        assert w[k]==old[k],k
    assert r["proof"]["stages"]==d["stages"]
    assert all(row["rp_rng"]==new["rp_rng"] for row,new in zip(old["rows"],w["rows"],strict=True))
    f=put(out/d["arm"]/(str(d["seed"])+".json.gz"),r)
    ancestors=[]
    prev=d["origin"]
    while prev is not None:
        root=read(h/f"{prev:04d}.receipt.json")
        ancestors.append([prev,root["status"],root["floor"],root["prefix"]])
        prev=root["origin"]
    print(d["arm"],d["seed"],d["index"],d["status"],d["floor"],flush=True)
    return dict(initial=d["file"],verified=f,arm=d["arm"],seed=d["seed"],trial=d["index"],inside=d["inside"],
                status=d["status"],floor=d["floor"],chain=ancestors,oracle=d["oracle"],trace=trace(w),
                end_cards=dict(deck(w["ov_end"])),end_relics=w["ov_end"]["relics"],fights=[
                    {k:f[k] for k in ("boss","enc","floor","entry","hp","win","potions","entry_step")} for f in w["settled"]])


def check_panel(name,tag):
    home=JOB/"panels"/name
    manifest=read(home/"complete.json")
    cfg=decode(manifest["plan"])
    out=JOB/"witness"/tag
    cases=[]
    best={}
    for ref in manifest["results"]:
        if not ref:
            continue
        g=decode(ref)
        h=home/g["arm"]/str(g["seed"])
        for p in g["receipts"]:
            d=decode(p)
            if d["status"] in ("Victory","Truncated"):
                cases.append((h,p))
            elif d["status"]=="Death" and d["inside"]:
                key=len(d["stages"]),d["floor"],d["prefix"]
                if d["arm"] not in best or key>best[d["arm"]][0]:
                    best[d["arm"]]=(key,h,p)
    # Also verify one deep failure per arm to avoid looking only at successes.
    cases.extend((h,p) for _,h,p in best.values())
    lab=ReplayLab(cfg["version"],out/"runtime")
    try:
        results=[rerun(lab,h,p,out) for h,p in cases]
        print(put(out/"index.json.gz",dict(cases=results,panel=pin(home/"complete.json"))))
    finally:
        lab.close()


if __name__=="__main__":
    check_panel(*sys.argv[1:])
