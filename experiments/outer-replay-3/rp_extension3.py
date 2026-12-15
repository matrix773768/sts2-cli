"""Post-hoc comparison of two earlier ancestors and a sibling in an already diagnostic domain."""
from domain3 import *
from rp_assess3 import pin,read,put,open_pin,ProcessPoolExecutor,spec,run_fold


def extend(n):
    old=JOB/"chain/contrast-neighbors"
    earlier=JOB/"chain/witness-neighbors"
    label="H-1813772708"
    physical=JOB/"study/neighbors/H/1813772708/complete.json"
    program=read(physical)
    selected={i:read(open_pin(program["receipts"][i])) for i in [24,73,88,103,113]}
    assert all(v["inside"] for v in selected.values())
    assert all(selected[i]["origin"]==parent for i,parent in [(73,24),(88,73),(113,88),(103,88)])
    group="history-neighbors"
    root=JOB/"chain"/group
    path=root/"cohort.json"
    # Deliberately reuse *keys* on additional physical routes. No repeated row is pooled twice.
    cases={label:[spec(selected[i]) for i in (24,73,103)]}
    if not path.exists():
        print(put(path,dict(time=now().isoformat(),n=96,code=sha(HERE/"rp_extension3.py"),
            entries={label:dict(candidates=cases[label])},physical=pin(physical),
            old=pin(old/"complete.json"),earlier=pin(earlier/"complete.json"),
            purpose="post hoc. Contrast #24, #73 and #103 on the exact 96 keys of #88 vs #113. No new confirm fold.")),flush=True)
    assert read(path)["entries"][label]["candidates"]==cases[label]
    with ProcessPoolExecutor(max_workers=n) as pool:
        data=run_fold(pool,group,"neighbors","contrast",96,cases,root)
    reference=read(old/"contrast.json.gz")[label]
    current=data[label]
    assert not set(reference)&set(current)
    assert len({tuple((t["key"],t["actor"]) for t in trial["rows"])
                for trial in (reference|current).values()})==1
    print(put(root/"complete.json",dict(cohort=pin(path),folds=[pin(root/"contrast.json.gz")])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    extend(int(sys.argv[1]))
