"""Validate the joint evidence against the pre-registered ranges, seals and curves."""
import re
from xml.etree import ElementTree
from scale import ARMS, OUT, REPO, START, assets, read, save, zipped

def main():
    d=read(OUT/"data-index.json")
    assert d["worlds"]==65536 and d["menus"]>=8192
    ranges=read(OUT/"protocol.json")
    assert ranges["natural_new"]==[START,START+49152-1]
    shards=zipped(assets.verify(d["files"]["shards"]))
    all_worlds=set()
    for shard in shards:
        ws=set(range(shard["first"],shard["first"]+shard["n"]))
        assert not (ws & all_worlds)
        all_worlds.update(ws)
        assets.verify(shard["raw"])
        assets.verify(shard["cache"])
    assert all_worlds==set(range(START-16384,START+49152))
    groups=zipped(assets.verify(d["files"]["roots"]))
    assert len(groups)==len({g["world"] for g in groups})==d["menus"]
    assert sum(len(g["actions"]) for g in groups)==d["branches"]
    for g in groups:
        assert g["world"] in all_worlds
        assert len(g["actions"])==len(g["outcomes"])
        assert g["split"]==("dev" if (g["world"]-START)%8==7 else "train")
    model=read(OUT/"model-index.json")
    seal=read(OUT/"sealed.json")
    assert set(seal)==set(["11A-C",*ARMS])
    for k,v in seal.items():
        assets.verify(v)
        expected=model["checkpoints"][k+"/best"] if k in ARMS else model["historical"]["C/best"]
        assert v["sha256"]==expected["sha256"]
    for v in [*model["historical"].values(),*model["checkpoints"].values(),*model["binaries"].values(),model["combat"],model["outside"]]:
        assets.verify(v)
    for kind,n,arms in [("confirm",8192,5),("milestone",1024,10)]:
        panel=read(OUT/(kind+".json"))
        assert panel["n"]==n and len(panel["arms"])==arms
        assert not (set(range(panel["range"][0],panel["range"][1]+1)) & all_worlds)
        for arm,summary in panel["arms"].items():
            assert sum(summary["statuses"].values())==summary["n"]==n
            assert sum(x["n"] for x in summary["boss"].values())==n
            assert sum(x["clears"] for x in summary["boss"].values())==summary["clears"]
        indexes=zipped(assets.verify(panel["index"]))
        for item in indexes:assets.verify(item)
    pred=read(OUT/"development.json")
    for v in pred.values():
        assets.verify(v["predictions"])
        assert v["selection"]["menus"]+v["additional"]["menus"]==v["combined"]["menus"]
    for v in read(OUT/"boss-sensitivity.json").values():
        assert len(v["boss_order"])==6 and v["swaps"]==v["menus"]*5
        assets.verify(v["observations"])
    ElementTree.parse(OUT/"training-curves.svg")
    report=REPO/"docs/m1-rep-11b-results.md"
    for link in re.findall(r"\]\(([^)]+)\)",report.read_text(encoding="utf8")):
        assert (report.parent/link).is_file(),link
    save(OUT/"verification.json",dict(natural_worlds=len(all_worlds),family_groups=len(groups),branches=d["branches"],
        raw_and_feature_shards=len(shards),confirmation_worlds=8192,native_confirmation_attempts=40960,
        milestone_worlds=1024,sealed_models_verified=True,disjoint_panels=True,historical_weights_verified=True))
if __name__=="__main__":main()
