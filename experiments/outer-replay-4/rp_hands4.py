"""Recover the first visible hand from native proof replay, no new search or synthetic coupling."""
from domain4 import *
from rp_audit3 import load,put,pin
from native22 import Proof,p
from collections import Counter
from rp_chain import stream
import re


def trace(proof,t):
    r=load(t["ref"])
    engine,actor=stream(t["tag"],t["seed"],t["index"])
    assert [t["seed"],r["draw"][1],engine]==r["draw"] and actor==t["actor"]
    w=r["world"]
    assert sig(w["tape"])==t["trace"]
    f=next(v for v in w["settled"] if v["boss"]==3)
    s=t["cut"]+1
    assert f["entry_step"]==s and f["boss"]==3
    assert f["actions"][0][1]==w["tape"][s]
    return dict(seed=t["seed"],key=r["draw"][1:],tape=w["tape"],s=s,f=f,win=t["win"],ref=t["ref"])


def reveal(proof,t,i):
    f=t["f"]
    pos=t["s"]+i
    native=t["tape"][pos]
    job=p.full(t["seed"],task="C",prefix=t["tape"][:pos],floor=f["floor"],act=3,enc=f["enc"],
        room=f["room"],boss=3,pct=0)
    job.update(search=False,eval=True,assist=False,sample=False,rp2_draw=t["key"],
               one_step=True,witness=True)
    w,=proof.check([job])
    row=w["rows"][0]
    assert row["full_menu"][native]==f["actions"][i][2]
    if row["native"]!=native:
        w,=proof.check([dict(job,script=[[row["key"],native]])])
        assert w["rows"][0]["board"]==row["board"]
        row=w["rows"][0]
    assert row["native"]==native and row["action"]==f["actions"][i][2]
    b=row["board"]
    assert b["hp"]==f["entry"] or i
    hand=[(c["kind"],c["level"]) for c in b["hand"]]
    cards=[sig(v) for v in b["hand"]]
    m=re.search(r"hand_idx: (\d+)",row["action"])
    kind=hand[int(m[1])] if m else None
    return dict(hand=hand,details=cards,round=b["round"],play=[row["action"],kind],hp=b["hp"])


def analyze(n):
    data=old("chains/contrast-neighbors.json.gz")["folds"]["contrast"]["H-1813772708"]
    q=[data[f"H-1813772708-{i:05}"]["rows"] for i in [88,113]]
    proof=Proof(open_pin(sealed()["proof3"]),False)
    out=[]
    try:
        for x,y in list(zip(*q,strict=True))[:n]:
            check()
            assert x["key"]==y["key"] and x["actor"]==y["actor"] and x["index"]==y["index"]
            pair=[trace(proof,t) for t in (x,y)]
            paths=[]
            for i in range(min(len(t["f"]["actions"]) for t in pair)):
                a,b=[reveal(proof,t,i) for t in pair]
                paths.append([a,b])
                if a["play"]!=b["play"]:
                    break
            a,b=paths[0]
            out.append(dict(index=x["index"],refs=[x["ref"],y["ref"]],paths=paths,
                first_diff=len(paths) if paths[-1][0]["play"]!=paths[-1][1]["play"] else None,
                same_action=a["play"][0]==b["play"][0],same_play=a["play"]==b["play"],
                same_order=a["details"]==b["details"],same_hand=sorted(a["details"])==sorted(b["details"]),
                common=sum((Counter(a["hand"])&Counter(b["hand"])).values()),size=[len(a["hand"]),len(b["hand"])],
                results=[x["win"],y["win"]]))
            if len(out)%16==0:
                print(len(out),flush=True)
    finally:
        proof.close()
    if n==96:
        assert len(out)==96 and sum(all(t["results"]) for t in out)==2
        print(put(JOB/"mechanism/openings.json.gz",dict(rows=out,code=sha(HERE/"rp_hands4.py"))))
    else:
        print(out[0]["paths"][0][0]["hand"],out[0]["paths"][0][1]["hand"])
    print({k:sum(t[k] for t in out) for k in ("same_action","same_play","same_order","same_hand","common")})


if __name__=="__main__":
    check()
    analyze(int(sys.argv[1]))
