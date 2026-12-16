"""Portable read-only integrity and arithmetic checks. No native or training client imports."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import fmean
import argparse,csv,hashlib,json,math

HERE=Path(__file__).resolve().parent
TABLE=HERE/"results"
ASSETS=HERE.parents[2]/"sts2-assets"
JOB=ASSETS/"experiment-logs/outer-replay-5/night"
BRANCH="53ad1f277be9f3bb9d84a9e120ccf79d49c107b3"


def digest(f):
    h=hashlib.sha256()
    with f.open("rb") as data:
        for block in iter(lambda:data.read(2**20),b""):
            h.update(block)
    return h.hexdigest()


def load(f):
    return json.loads(f.read_bytes())


def data(name):
    with (TABLE/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def match(root,mapping):
    for key,item in mapping.items():
        path=(root/key).resolve()
        assert path.is_relative_to(root.resolve()) and path.is_file(),key
        if isinstance(item,dict):
            assert key==item["path"] and path.stat().st_size==item["bytes"],key
            item=item["sha256"]
        assert digest(path)==item,key


def basic():
    candidates=data("storage/candidates")
    protected=data("storage/protected")
    all_rows=candidates+protected
    assert len({r["稳定ID"] for r in all_rows})==len(all_rows)
    assert all(r["级别"] in ("A","B","C") for r in candidates)
    assert all(r["级别"]=="P" for r in protected)
    for m in data("storage/grades"):
        xs=[r for r in all_rows if r["级别"]==m["group"]]
        for english,chinese in (("files","文件数"),("names","名称数"),("physical","分配字节"),("logical","逻辑字节")):
            assert sum(int(t[chinese]) for t in xs)==int(m[english])
    assert sum(int(r["分配字节"]) for r in all_rows)==301375628880
    assert sum(int(r["分配字节"]) for r in candidates)==129694515200
    assert sum(int(r["分配字节"]) for r in candidates if r["级别"]!="C")==18328612864
    models=data("evidence/models")
    assert len(models)==26
    seeds=set(int(r["held"]) for r in models if r["held"]!="full")
    assert len(seeds)==25
    for row in models:
        s=int(row["held"]) if row["held"]!="full" else None
        assert set(json.loads(row["donors"]))==seeds-{s}
        assert s not in json.loads(row["previous_donors"])
    assays=data("standard/measurements")
    assert len({(r["seed"],r["key"],r["mode"],r["enemy"]) for r in assays})==len(assays)==2880
    assert sum(int(r["n"]) for r in assays)==11520
    assert len({r["key"] for r in assays})==768
    assert len(data("tactical/frozen"))==60
    labels=data("model/labels")
    for stage,n in [("development",1536),("refresh",1152)]:
        v={r["stage"]:r for r in labels if r["part"]==stage and r["enemy"]=="all"}
        assert int(v["first"]["labels"])==n
        assert v["first"]["wins"]==v["last"]["labels"]
    for r in data("reserve/overall"):
        assert abs(int(r["first"])/int(r["assigned"])-float(r["p1"]))<1e-7
        assert abs(int(r["won"])/int(r["assigned"])-float(r["p12"]))<1e-7
    print("OK: storage accounting, model exclusions, measurements and resources")


def confirmation(rows):
    for r in rows:
        n=int(r["n"])
        if n==0:
            assert not int(r["arrived"]) and not int(r["stable"]) and not int(r["wins"])
            assert not float(r["p12"]) and not float(r["z12"])
            continue
        assert n==48 and 0<=int(r["wins"])<=int(r["first"])<=n
        assert int(r["stable"])==int(int(r["screen"])>=1 and int(r["wins"])>=5)
        assert abs(float(r["p12"])-int(r["wins"])/n)<1e-7
        assert abs(float(r["z12"])-float(r["p1"])*float(r["z2"] or 0))<1e-7
        assert bool(r["z2"])==bool(int(r["first"]))


def readouts():
    rows=data("selection/confirm")
    confirmation(rows)
    arms=defaultdict(dict)
    for t in rows:
        if t["width"]=="6":
            arms[t["seed"]][t["arm"]]=t
    assert len(rows)==125 and len(arms)==24 and all(len(v)==5 for v in arms.values())
    diff=lambda name:[float(v["joint"][name])-float(v["H"][name]) for v in arms.values()]
    dz=diff("z12")
    gate=load(TABLE/"selection/gate.json")
    changed=sum(v["joint"]["id"]!=v["H"]["id"] for v in arms.values())
    assert changed==len(gate["results"]["full"]["changed"])
    assert math.isclose(fmean(dz),gate["results"]["full"]["z12"]["mean"],abs_tol=1e-7)
    ok=dict(worlds=len(arms)>=8,changed=changed>=3,z12=sum(dz)>0,multiple=sum(d>0 for d in dz)>=3,
        drop=sum(dz)>max(dz),p12=sum(diff("wins"))>=0,stable=sum(diff("stable"))>=0)
    assert ok==gate["decision"] and all(ok.values())==gate["passes"]
    roles=data("growth/roles")
    assert len(roles)==240 and len(set(t["name"] for t in roles))==48
    assert Counter(t["arm"] for t in roles)==Counter({k:48 for k in ("X0","Y0","old","X","Y")})
    for t in roles:
        if t["stable"]:
            assert int(t["stable"])==int(int(t["wins_16"] or 0)>=1 and int(t["wins_48"] or 0)>=5)
    assert len(data("growth/shadow"))==48
    assert len(data("growth/budget"))==288
    if (TABLE/"fresh").exists():
        fresh=data("fresh/confirm")
        confirmation(fresh)
        expected={"H","M"} if gate["passes"] else {"H","resource","joint"}
        assert {r["arm"] for r in fresh}==expected
        assert len(fresh)==len(expected)*len({r["seed"] for r in fresh})
        assert not {r["seed"] for r in fresh}&{r["seed"] for r in rows}
    print("OK: fixed gate, paired growth, fresh readout")


def costs():
    jobs=data("cost/jobs")
    report=load(TABLE/"cost/resources.json")
    assert len(jobs)==report["jobs"] and not report["outstanding"] and not report["active_after"]
    assert not report["deadline"] and not report["forced"]
    assert report["volume_min"]>110000000000 and report["peak_allocation_bound"]<25000000000
    assert abs(sum(float(r["cpu"]) for r in jobs)-report["cpu_s"])<.001
    assert all(int(r["final"])==0 for r in jobs)
    assert {r["task"] for r in jobs if int(r["exit"])}==set(report["failures"])
    checks=data("evidence/physical")
    for row in checks:
        for k in ("b","c"):
            assert int(row[k+"_samples"])==int(row[k+"_full"])+int(row[k+"_rejected"])
    counts={r["scope"]:int(r["n"]) for r in checks}
    assert counts["standard"]==11520 and counts["development"]==1536 and counts["held_refresh"]==1152
    assert counts["tactical-96"]==counts["tactical-384"]==60
    assert counts["fixed-qualify"]==2032 and counts["fixed-screen"]==2800
    assert counts["growth-archive"]+1==3080
    assert counts["companion-controls"]==1200
    panel={(r["name"],r["arm"]):r for r in data("growth/controls")}
    assert len(panel)==60
    for t in data("growth/held"):
        for arm in ("X","Y"):
            d=panel[t["name"],arm]
            assert abs(float(d["z12_48"])-float(t["z12_48_"+arm]))<1e-7
    print("OK: physical proof counts, final Job receipts and cost")


def verify(local=False,closed=True):
    if not __debug__:
        raise RuntimeError("Run without -O to enable integrity checks")
    index=load(TABLE/"evidence/index.json")
    assert index["base"]==BRANCH
    assert digest(HERE.parents[1]/"docs/outer-replay-5-contract.md")==index["contract"]
    basic()
    readouts()
    costs()
    if closed:
        manifest=load(TABLE/"manifest.json")
        match(TABLE,manifest)
        assert set(manifest)=={p.relative_to(TABLE).as_posix() for p in TABLE.rglob("*")
                              if p.is_file() and p!=TABLE/"manifest.json"}
    if local:
        match(ASSETS,index["sources"])
        for t in data("cost/jobs"):
            receipt=JOB/"tasks"/t["task"]/"jobs"/t["filename"]
            assert digest(receipt)==t["sha256"]
            r=load(receipt)
            assert digest(receipt.parents[1]/r["log"])==t["log_sha256"]
            if t["code_sha256"]:
                assert digest(receipt.parents[1]/"code.json")==t["code_sha256"]
        if closed:
            seal=load(JOB/"closed.json")
            assert seal["manifest"]==digest(TABLE/"manifest.json")
            match(HERE,seal["code"])
        print("OK: local evidence roots, binaries, weights and task receipts")
    if closed:
        print("OK: manifest",digest(TABLE/"manifest.json"))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--local",action="store_true",help="verify the local evidence index and Job receipts")
    parser.add_argument("--deep",action="store_true",help="also hash physical sample and proof payloads under the task root")
    opt=parser.parse_args()
    verify(opt.local or opt.deep)
    if opt.deep:
        from deep5 import verify_assets
        verify_assets(ASSETS,load(TABLE/"evidence/index.json"),data("evidence/physical"))
