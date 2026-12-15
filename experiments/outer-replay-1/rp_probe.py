"""Recover historical complete prefixes in an independent process; warm starts are development only."""
from cradle import *
from rp_run import *
from rp_readback import decode
from rp_lab import receipt
from rp_marks import progress,label,check as mark_test


def paths():
    for panel in ("development4","holdout","progress","frontier"):
        local=PREV/"results"/panel
        source=read(local/"sources.json")["results"]
        data=decode(source)
        for g in data["groups"]:
            refs=decode(g["summary"])["receipts"]
            for r in g["rows"]:
                if r["status"]=="Death" and r["inside"] and len(r["stages"])==3:
                    yield dict(panel=panel,arm=g["arm"],seed=g["seed"],trial=r["index"],ref=refs[r["index"]])


def world(item):
    return decode(decode(item["ref"])["file"])["record"]["world"]


def fixed(lab,seed,w):
    def choose(req):
        assert req["preview"] is None
        return receipt(req,w["tape"][req["step"]],reason="verified root")
    r=lab.play(seed,choose)
    fresh=r["world"]
    assert r["verified"] and r["prefix"]==0
    assert all(fresh[k]==w[k] for k in ("tape","status","ov_end","settled","ov_fights","act2_milestones"))
    return r


def probe(tag,ver):
    check()
    mark_test()
    verify_backend()
    h=JOB/"probe"/tag
    lab=ReplayLab(ver,h/"runtime")
    results=[]
    base=lab.cpu()
    try:
        seen=set()
        for item in paths():
            w=world(item)
            key=sig([item["seed"],w["tape"]])
            if key in seen:
                continue
            seen.add(key)
            answer,=lab.audit_extra.check([dict(seed=item["seed"],act2_replay=w["tape"])])
            assert answer["death"] and not answer["victory"] and answer["end"]==w["ov_end"]
            assert answer["rp_stamps"]==[[r["step"],r["rp_rng"]] for r in w["rows"]]
            f=w["settled"][-1]
            assert f["boss"]==4 and not f["win"]
            start=next(v for v in answer["rr_trail"] if v[2]==4)
            assert start[0]==f["entry_step"]
            print(item["seed"],item["trial"],start[1],f["entry"],start[6],answer["rr_dead"],flush=True)
            m=progress(f["enc"],start[6],answer["rr_dead"],False)
            results.append(dict(**item,key=key,frames=answer["rr_trail"],dead=answer["rr_dead"],mark=m,
                hp=f["entry"],enemy=f["enc"],first=w["settled"][-2]["enc"],steps=len(w["tape"])))
        # Inspect the known long combat by the exact last completed input.
        cutoff=read(PREV/"results/learning/technical.json")["incomplete"][0]
        old=decode(cutoff["file"])["record"]["world"]
        replay,=lab.audit_extra.check([dict(seed=cutoff["seed"],act2_replay=old["tape"])])
        assert replay["end"]==old["ov_end"] and replay["steps"]==2500
        trail=[v for v in replay["rr_trail"] if v[1]==cutoff["enemy"]]
        print("stall",len(trail),trail[:1],trail[-1:],flush=True)
        print(put(h/"evidence.json.gz",dict(results=results,cutoff=cutoff,stall=trail,
            cpu=lab.cpu()-base,backend=pin(JOB/ver/"backend.json"))))
    finally:
        lab.close()


if __name__=="__main__":
    probe(*sys.argv[1:])
