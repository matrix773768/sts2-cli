"""Pre-execution natural reservation, plus witness-specific diagnostic rectangles."""
from demand_config import *
from native_jobs import Dataset, workers, fight, fulljob, run, script, held_worlds
def natural(confirmation=False):
    panel_name="confirmation" if confirmation else "natural"
    ids=list(range(3761000000,3761001024)) if confirmation else list(range(3760900000,3760900256))
    ds=Dataset()
    excluded={w for w, in ds.db.execute("select distinct world from root")}|held_worlds()
    ds.close()
    assert not set(ids)&excluded
    goals=[[a,l] for l in (0,4,12) for a in (6,18,30)] if confirmation else [[8,0],[24,0],[8,7],[24,7]]
    save(OUT/("confirmation-design.json" if confirmation else "design.json"),dict(worlds=ids,goals=goals,epochs=48,seed=SEED,
        selection="final fixed epoch; no evaluation-based selection",
        held="(7*a+11*l)%13 == 3; remove both initial and dynamic training combinations",
        rule="one accessible combat entry per donor minimizing sha256(seed,floor,enc); goals fixed before execution"))
    panel=[]
    with workers(scratch=OUT) as w:
        for off in range(0,len(ids),32):
            jobs=[dict(fulljob(s),record_roots=True) for s in ids[off:off+32]]
            for j,r in zip(jobs,run(w,jobs),strict=True):
                assert not r["interventions"]
                es=[e for e in r["entries"] if e["room"] in ("Weak","Normal","Elite","Boss")]
                if not es:continue
                e=min(es,key=lambda e:stable("rep9d",j["seed"],e["floor"],e["enc"]))
                root=dict(e,seed=j["seed"],prefix=r["tape"][:e["pos"]],assist=False,id=stable("root",j["seed"],e["floor"]))
                panel.append(dict(root=root,job=fight(root,0),goals=goals,panel=panel_name,world=j["seed"]))
    zipout(OUT/(panel_name+".json.gz"),panel);print(panel_name,"roots",len(panel))
def historical():
    ds=Dataset();panel=[]
    for g in gz(OUT/"validation-certified.json.gz"):
        r=g["routes"][0];item=ds.source("validation",r["ep"]);ep=item["episode"]
        a,b=sorted(x["a"] for x in g["routes"]);l,m=sorted(x["l"] for x in g["routes"])
        goals=[[v,k] for k in sorted({l,m} if l!=m else {m,m+4}) for v in sorted({a,b} if a!=b else {a,a+6})]
        panel.append(dict(root=item["root"],job=dict(item["job"],prefix=item["root"]["prefix"],script=script(ep,r["i"])),
            goals=goals,panel="historical",world=g["world"],group=g))
    ds.close();zipout(OUT/"historical.json.gz",panel)
if __name__=="__main__":
    if sys.argv[1]=="historical":historical()
    else:natural(sys.argv[1]=="confirmation")
