"""Verify training continuity, sealed selection, native binding and historical milestone replay."""
import re,json,math
from xml.etree import ElementTree
from contract import *
def main():
    spec=read(OUT/"sealed.json");idx=read(OUT/"model-index.json");curve=read(OUT/"B-XL-curve.json")
    timing=read(OUT/"block-timings.json");compute=read(OUT/"compute.json");source=read(OUT/"source-audit.json")
    oldcurve=read(prior.OUT/"B-XL-curve.json")
    assert curve[:128]==oldcurve and [r["step"] for r in curve]==list(range(256,spec["end"]+1,256))
    assert [r["step"] for r in timing]==[r["step"] for r in curve[128:]]
    assert all(r["wall_seconds"]>0 and math.isfinite(r["wall_seconds"]) for r in timing)
    assert spec["interval_best_step"]==min(curve[128:],key=lambda x:x["score"])["step"]
    assert spec["all_time_best_step"]==min(curve,key=lambda x:x["score"])["step"]
    assert spec["end"]==TARGET or read(OUT/"training-end.json")["outcome"] in ("budget","numerical","engineering")
    assert spec["end"]<=TARGET and compute["seconds_remaining_when_training_finished"]>=1200
    assert source["packed_files"]==16384 and source["eligible"]==229345
    assert read(OUT/"frozen-before.json")==read(OUT/"frozen-after.json")==pins()
    for d in spec["index"].values():assets.verify(d)
    assert idx["frozen_best"]["sha256"]==spec["index"]["A"]["sha256"]
    assert idx["source_latest"]["sha256"]==spec["index"]["B"]["sha256"]
    assert 4120262144<4130000000<4140008192<4150001024<4160000000<4160016384<MILE<MILE+1024<CONF
    assert read(OUT/"protocol.json")["confirmation"]["first"]==CONF
    for kind,n in [("milestone",1024),("confirm",16384)]:
        d=read(OUT/(kind+".json"));assert d["n"]==n and d["actual_runs"]==n*len(set(d["aliases"].values()))
        assert d["earliest_estimated_start"]>=spec["epoch"]
        for e in zipped(assets.verify(d["index"])):assets.verify(e)
        for arm,v in d["arms"].items():
            assert v["n"]==sum(v["statuses"].values())==sum(b["n"] for b in v["boss"].values())==n
            assert sum(b["clears"] for b in v["boss"].values())==v["clears"]
        for label,v in d["paired"].items():
            a,b=label.split(" minus ")
            gap=d["arms"][a]["clears"]-d["arms"][b]["clears"]
            assert v["gains"]-v["losses"]==gap and abs(n*v["mean"]-gap)<1e-8
    def replay(panel,arm):
        all_obs={}
        for e in zipped(assets.verify(panel["index"])):
            for r in zipped(assets.verify(e))["rows"]:
                if r["arm"]==arm:
                    all_obs[r["world"]]=[r[k] for k in ("status","steps","hash","end","all_card_picks")]
        return all_obs
    prior_runs=replay(read(prior.OUT/"milestone.json"),"B-XL@32768")
    new_runs=replay(read(OUT/"milestone.json"),spec["groups"]["milestone"]["32768"])
    assert prior_runs==new_runs and len(new_runs)==1024
    dev=read(OUT/"development.json");assert set(dev)==set(spec["unique"])
    for stats in dev.values():
        assert stats["independent"]["all"]["n"]==49150 and stats["historical"]["menus"]==1081
        assert sum(1 for s in stats["independent"] if s.startswith("boss/"))==6
        assets.verify(stats["predictions"])
    ElementTree.parse(OUT/"learning-curves.svg")
    doc=REPO/"docs/m1-rep-11d-results.md"
    for link in re.findall(r"\]\(([^)]+)\)",doc.read_text(encoding="utf8")):
        assert (doc.parent/link).is_file(),link
    save(OUT/"verification.json",dict(verified_epoch=now(),seconds_remaining=END-now(),resume_prefix_windows=128,
        new_windows=len(timing),new_updates=spec["end"]-32768,all_time_best=spec["all_time_best_step"],new_best=spec["interval_best_step"],
        identical_32768_native_replays=len(new_runs),primary_comparison="C minus A",confirm_worlds=16384,
        labeled_training_worlds=229345,all_shard_indexes_and_seals_verified=True))
if __name__=="__main__":main()
