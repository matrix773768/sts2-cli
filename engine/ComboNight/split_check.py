"""Check natural-world family allocation against the sealed prior natural panels."""
from identity import *
contract=read(OUT/"protocol.json");new={k:[v[0],v[0]+v[1]-1] for k,v in contract["splits"].items()}
new["production-pilot"]=[4280800000,4280800031]
spans=sorted((a,b,k) for k,(a,b) in new.items())
assert all(x[1]<y[0] for x,y in zip(spans,spans[1:]))
prior={}
for experiment in ("rep12a-v1","rep12a1-v1"):
    for split in (ASSET/"trajectories"/experiment).iterdir():
        if not split.is_dir():continue
        paths=sorted(p for p in split.glob("*.json.gz") if p.name.split(".")[0].isdigit())
        if not paths:continue
        first=read(paths[0]);last=read(paths[-1]);lo=first[0]["world"];hi=last[-1]["world"]
        assert all(lo<=int(p.name.split(".")[0])<=hi for p in paths)
        assert all(hi<a or lo>b for a,b,_ in spans)
        prior[experiment+"/"+split.name]=dict(low=lo,high=hi,shards=len(paths))
write(OUT/"world-disjointness.json",dict(prior=prior,reservations=new,all_disjoint=True,
      common_roots="Paired arms intentionally share a world within a final panel. Single and whole-run panels use separate allocations."))
