"""Cross-check frozen model hashes, ancestry ranges, outcomes, receipts and report links."""
import re
from xml.etree import ElementTree
from settings import *
def verify_sources():
    data=read(OUT/"data-index.json");start=time.time()
    for row in zipped(assets.verify(data["increment_manifest"])):
        for k in ("raw","cache","packed"):assets.verify(row[k])
    save(OUT/"increment-hash-audit.json",dict(manifest_sha256=data["increment_manifest"]["sha256"],
         verified_files=3*data["new_worlds"]//16,elapsed_seconds=time.time()-start))

def main():
    data=read(OUT/"data-index.json");audit=read(OUT/"historical-cache-audit.json")
    seal=read(OUT/"sealed.json");model=read(OUT/"model-index.json");dev=read(OUT/"development.json")
    prior=zipped(assets.verify(data["old_manifest"]))
    new=zipped(assets.verify(data["increment_manifest"]))
    historical=zipped(assets.verify(audit["historical_compact"]))
    full=read(OUT/"increment-hash-audit.json")
    assert full["manifest_sha256"]==data["increment_manifest"]["sha256"] and full["verified_files"]==3*len(new)
    assert [r["first"] for r in prior]==[r["first"] for r in historical]==list(range(native.START,START,16))
    assert [r["first"] for r in new]==list(range(START,START+data["new_worlds"],16))
    assert data["worlds"]==len(prior+new)*16
    assert sum(data["increment"]["statuses"].values())==data["new_worlds"]
    assert data["increment"]["counts"]["dev"]==data["new_worlds"]//8
    for r in new[::64]:
        for k in ("raw","cache","packed"):assets.verify(r[k])
    for e in [*model["checkpoints"].values(),model["combat"],model["outside"],model["retained_c_large"],*model["binaries"].values()]:
        assets.verify(e)
    assert seal["confirm"]["B-large"]["sha256"]==model["frozen_baseline"]["sha256"]
    for a in ("B-long","B-XL"):
        c=read(OUT/(a+"-curve.json"));assert [r["step"] for r in c]==list(range(256,c[-1]["step"]+1,256))
        assert seal["confirm"][a]["step"]==min(c,key=lambda r:r["score"])["step"]
        assert seal["confirm"][a]["sha256"]==model["checkpoints"][a+"/best"]["sha256"]
    obs={}
    for kind,first in [("milestone",MILE),("confirm",CONF)]:
        p=read(OUT/(kind+".json"))
        assert p["range"][0]==first and p["range"][1]<first+(16384 if kind=="confirm" else 1024)
        assert p["first_start_estimate"]>=seal["frozen_epoch"]
        assert set(p["arms"])==set(seal[kind])|{"A"}
        idx=zipped(assets.verify(p["index"]))
        assert len(idx)*8==p["n"] and len({r["path"] for r in idx})==len(idx)
        for item in idx:assert assets.verify(item).stat().st_mtime>=seal["frozen_epoch"]
        for arm,m in p["arms"].items():
            assert sum(m["statuses"].values())==m["n"]==p["n"]
            assert sum(x["n"] for x in m["boss"].values())==m["n"] and len(m["boss"])==6
            assert sum(x["clears"] for x in m["boss"].values())==m["clears"]
        for k,z in p["paired"].items():
            a,b=k.split(" minus ");assert z["gains"]-z["losses"]==p["arms"][a]["clears"]-p["arms"][b]["clears"]
        obs[kind]=dict(worlds=p["n"],actual_runs=p["n"]*len(p["arms"]))
    assert native.START+data["worlds"]<4130000000<4140008192<4150001024<CONF<CONF+16384<MILE
    expected_eligible=audit["eligible_training_worlds"]+sum(data["increment"]["statuses"].get("train/"+s,0) for s in ("Death","Boss1Clear"))
    training_log=(LOG/"train-B-XL.log").read_text(encoding="utf8")
    assert int(re.search(r"^loaded (\d+) ",training_log,re.M)[1])==expected_eligible
    for k,z in dev.items():
        assert z["historical"]["menus"]==1081 and z["independent"]["all"]["n"]==2*(data["increment"]["statuses"].get("dev/Death",0)+data["increment"]["statuses"].get("dev/Boss1Clear",0))
        assert all(any(s.startswith(g) for s in z["independent"]) for g in ("boss/","floor/","deck/","hp/"))
        assets.verify(z["predictions"])
    ElementTree.parse(OUT/"training-curves.svg")
    report=REPO/"docs/m1-rep-11c-results.md"
    for link in re.findall(r"\]\(([^)]+)\)",report.read_text(encoding="utf8")):
        assert (report.parent/link).is_file(),link
    save(OUT/"verification.json",dict(worlds=data["worlds"],new_shards=len(new),reused_shards=len(prior),historical_cache_audit=audit["full_tensor_draw_checks"],
        new_full_tensor_draw_checks=data["increment"]["counts"]["exact_draw_checks"],disjoint=True,expanded_training_eligible=expected_eligible,common_init=model["common_initial"],
        frozen_seals_verified=True,observations=obs,finished_epoch=time.time(),budget_seconds_remaining=END-time.time()))
if __name__=="__main__":
    if "--data" in sys.argv:verify_sources()
    else:main()
