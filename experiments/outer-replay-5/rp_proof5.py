"""Verify content-addressed receipts and primary independent proof accounting in read-only passes."""
from rp_tables5 import *
from rp_check4 import accounted,tests
from rp_pool5 import put5
from rp_features3 import metrics
from rp_chain import stream
from rp_pick5 import PHASES

INDEX=JOB/"evidence"


def tracked(t):
    p=ASSET/t["path"]
    assert p.is_relative_to(JOB) and ".." not in p.parts
    buf=p.read_bytes()
    assert len(buf)==t["bytes"] and sha256(buf).hexdigest()==t["sha256"]
    return orjson.loads(gzip.decompress(buf) if p.suffix==".gz" else buf)


def count(q,x):
    for k in ("b","c"):
        n=x.get(k+"_samples",0)
        m=x.get(k+"_verified",0)
        assert 0<=m<=n
        q[k+"_samples"]+=n
        q[k+"_full"]+=m
        q[k+"_rejected"]+=n-m
    q["transitions"]+=x.get("transitions",0)


def single(q,r):
    p=tracked(r)
    data=tracked(p["payload"])
    q["stored"]+=r["bytes"]+p["payload"]["bytes"]
    assert [t["label"] for t in data["samples"]]==p["rows"]
    for s in data["samples"]:
        x=s["label"]
        y=s["proof"]
        assert y["verified"] and not y["invalid"] and y["status"] in ("Death","BattleVictory")
        assert x["won"]==y["win"]==(y["status"]=="BattleVictory") and x["trace"]==sig(y["actions"])
        assert y["short_verified"]==sum(x["profile"].get(k+"_verified",0) for k in "bc")
        assert p["enemy"]==x["enemy"] and x["before"]==data["spec"]["state"]
        count(q,x["profile"])
        q.update(dict(single=1,fights=1,play=x["play_cpu"],proof=x["proof_cpu"],n=1,victory=int(x["won"])))


@lru_cache(None)
def diagnostic_hash():
    return read(JOB/"stage5a/backend.json")["proof3"]["sha256"]


def chain(q,r,used):
    p=tracked(r)
    obj=tracked(p["ref"])
    token=(p["before"],p["tag"],p["index"],p.get("arm",p.get("target","")),p["origin"]["sha256"])
    assert token not in used
    used.add(token)
    assert obj["verified"] and obj["identity"]==p["who"]=="O96-SF8"
    assert obj["status"] in ("Victory","Death") and p["win"]==(obj["status"]=="Victory")
    assert obj["seed"]==p["seed"]
    assert (int(p["key"]),p["actor"])==stream(p["tag"],p["seed"],p["index"])
    assert p["diagnostic"]
    assert p["diagnostic_proof"]==diagnostic_hash()
    assert all(b["mark"]["hp"]==b["actual"]["hp"] for b in p["bouts"])
    assert 1+int(p["bouts"][0]["mark"]["won"])==len(p["bouts"])
    if len(p["bouts"])>1:
        assert p["bouts"][0]["after"]==p["bouts"][1]["before"]
        assert p["win"]==p["bouts"][1]["mark"]["won"]
    else:
        assert not p["win"]
    accounted(p["profile"],obj)
    count(q,p["profile"])
    q.update(dict(n=1,fights=len(p["bouts"]),first=len(p["bouts"])-1,victory=int(p["win"]),
                  stored=r["bytes"]+p["ref"]["bytes"],play=obj["cpu_run"],proof=obj["cpu_proof"]))
    return p


def archive(q,r):
    meta=tracked(r)
    rows=[tracked(v) for v in meta["receipts"]]
    for i,t in enumerate(rows):
        assert i==t["index"] and t["seed"]==meta["seed"] and t["arm"]==meta["method"]
        assert t["inside"]==(t["cpu"]<=meta["cap"])
        p=tracked(t["file"])
        assert t["status"]==p["status"]
        q.update(dict(stored=t["file"]["bytes"]+meta["receipts"][i]["bytes"],attempts=1,
                      excess=int(not t["inside"])))
        if p["verified"]:
            q.update(dict(play=t["cpu_run"],proof=t["cpu_proof"]))
        else:
            # rp_world_run.safe records two equal native refusals. There is no
            # verified game, fight count or CPU split. The full attempt is charged.
            assert t["status"] in ("NativeCRejected","ProjectionRejected")
            a,b=p["attempts"]
            assert a["status"]==b["status"]==t["status"] and a["requests"]==b["requests"]
            assert a["stderr"].split("panicked at")[-1]==b["stderr"].split("panicked at")[-1]
            q.update(dict(collector_rejected=1,unsplit_cpu=t["increment"]))
        if t["status"] not in ("Death","Victory"):
            q["unresolved"]+=1
            continue
        assert p["verified"] and p["identity"]=="O96-SF8"
        accounted(p["search"],p)
        count(q,p["search"])
        q.update(dict(n=1,fights=t["fights"],victory=int(t["status"]=="Victory"),
            first=int(len(t.get("marks") or [])==2),arrivals=int(bool(t.get("marks")))))
    assert set(meta["stats"]["witness"])=={t["index"] for t in rows if t["status"]=="Victory"}


def sources(scope):
    for tag in ("standard","development","held_refresh"):
        if scope==tag:
            yield tag,JOB/f"batches/{tag}-complete.json.gz","refs"
    if scope=="target":
        yield scope,JOB/"face/complete.json.gz","refs"
    if scope=="reserve":
        for name in ("initial","refresh"):
            yield scope+"-"+name,JOB/f"reserve/{name}.json.gz","refs"
    if scope in ("fixed","future","growth"):
        runs=[p for p,n,w in PHASES] if scope!="growth" else ["discover","refresh","screen","confirm"]
        for name in runs:
            yield scope+"-"+name,JOB/scope/name/"complete.json.gz","scores" if scope=="growth" else "results"
    if scope in ("future","growth"):
        tags=sorted(read(JOB/"growth/all.json.gz")["studies"]) if scope=="growth" else [read(JOB/"future/assigned.json.gz")["name"]]
        for name in tags:
            yield scope+"-archive",JOB/"study"/name/"done.json","files"
            yield scope+"-cold",JOB/"witness"/name/"closed.json","rows"


def audit(scope):
    gate(200000000,False)
    tests()
    dest=INDEX/(scope+".json.gz")
    if dest.exists():
        print(pin(dest),flush=True)
        return
    books=list(sources(scope))
    assert books
    groups=defaultdict(Counter)
    used=set()
    pins=[]
    for label,path,key in books:
        q=groups[label]
        pins.append(pin(path))
        data=read(path)[key]
        if key in ("results","scores"):
            for j,v in enumerate(data.values()):
                if j%50==0:
                    gate(150000000,False)
                assert metrics([chain(q,x,used) for x in v["refs"]])==v["metrics"]
        else:
            for j,r in enumerate(data):
                if j%250==0:
                    gate(150000000,False)
                if label=="standard":
                    single(q,r)
                elif key=="files":
                    archive(q,r)
                elif key=="rows":
                    x=tracked(r)
                    original=tracked(x["original"])
                    evidence=tracked(x["evidence"])
                    assert original["file"]==x["immutable"]
                    assert x["status"]==evidence["status"]=="Victory" and evidence["verified"]
                    accounted(evidence["search"],evidence)
                    count(q,evidence["search"])
                    q.update(dict(n=1,fights=original["fights"],victory=1,stored=x["evidence"]["bytes"],
                                  play=evidence["cpu_run"],proof=evidence["cpu_proof"]))
                else:
                    chain(q,r,used)
    if scope in ("future","growth"):
        assert groups[scope+"-archive"]["victory"]==groups[scope+"-cold"]["n"]
    print(scope,[(k,g["n"],g["fights"],g["victory"],g["unresolved"]) for k,g in groups.items()],flush=True)
    print(put5(dest,dict(groups=dict(groups),pins=pins,code=sha(HERE/"rp_proof5.py"),at=now().isoformat())))


if __name__=="__main__":
    # The receipt trees contain no reference cycles. Skip scanning them for cycles.
    import gc
    gc.disable()
    for scope in sys.argv[1:]:
        audit(scope)
