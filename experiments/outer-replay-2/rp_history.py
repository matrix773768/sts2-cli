"""All RP1 panel arms, including the overrun, distinct from the adaptive pursuits."""
from rp_shuffle import *

DEST=JOB/"credit/prior"
LIMIT=4


def plan():
    rows=[]
    for g in read(ONE/"results/search/groups.json.gz"):
        for t in g["rows"]:
            if t["status"]!="Death" or len(t.get("marks",[]))!=2:
                continue
            rows.append(dict(key=f'{g["arm"]}-{g["seed"]}-{t["index"]:04}',arm=g["arm"],seed=g["seed"],
                ref=t["file"],index=t["index"],z=t["marks"][-1]["z"],inside=t["inside"],hp=t["marks"][-1]["hp"]))
    print(put(DEST/"plan.json",dict(settings=rows,identity=STOCK,n=LIMIT,
           policy="every failed last of RP1 assigned and supplementary panels, no filtering",
           code=sha(HERE/"rp_history.py"),source=sha(ONE/"results/search/groups.json.gz"),
           when=now().isoformat())),flush=True)


def process(count):
    if not (DEST/"plan.json").exists():
        plan()
    cfg=read(DEST/"plan.json")
    assert sha(HERE/"rp_history.py")==cfg["code"]
    todo=[("prior",x,range(LIMIT)) for x in cfg["settings"]]
    with ProcessPoolExecutor(max_workers=count) as pool:
        files=sum(pool.map(block_last,todo),[])
    print(put(DEST/"complete.json",dict(plan=pin(DEST/"plan.json"),rows=files)),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    process(int(sys.argv[1]))
