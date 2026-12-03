"""Verify the physical packed files referenced by the inherited training data indexes."""
from contract import *
def main():
    start=now()
    d=read(prior.OUT/"data-index.json");h=read(prior.OUT/"historical-cache-audit.json")
    old=zipped(assets.verify(h["historical_compact"]))
    new=zipped(assets.verify(d["increment_manifest"]))
    descriptors=[r["compact"] for r in old]+[r["packed"] for r in new]
    assert [r["first"] for r in old+new]==list(range(4120000000,4120262144,16))
    for item in descriptors:assets.verify(item)
    previous={}
    for name in ("11a","11b","11c"):
        report=REPO/f"experiments/m1-rep-{name}/confirm.json"
        bounds=read(report)["range"]
        assert bounds[1]<CONF or CONF+16383<bounds[0]
        previous[name]=bounds
    assert 4120262143<MILE and MILE+1023<CONF
    save(OUT/"source-audit.json",dict(previous_formal_ranges=previous,worlds=d["worlds"],eligible=229345,packed_files=len(descriptors),packed_bytes=sum(r["size"] for r in descriptors),
        old_manifest=h["historical_compact"],new_manifest=d["increment_manifest"],seconds=now()-start,
        previous_reports=["experiments/m1-rep-11c/data-index.json","experiments/m1-rep-11c/historical-cache-audit.json"],
        confirmation_worlds=[CONF,CONF+16383],milestone_worlds=[MILE,MILE+1023]))
if __name__=="__main__":main()
