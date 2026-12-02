"""Record mechanism landmarks in a second ledger-only observer on the locked paired panel."""
import sys
import build
from evaluate import assets, pool, run, load, save, job

def main():
    panel=load("latest.json.gz")
    roots={r["id"]:r for r in load("roots.json.gz")}
    jobs=[job(roots[r["id"]],r["pct"],r["sample"]) for r in panel if r["stage"]>1]
    with pool("latest",assets.resolve("engine-builds/rep9a-phases/target/release/rep4a1.exe")) as w:
        rows=run(w,jobs)
    result=[]
    for j,r,old in zip(jobs,rows,(r for r in panel if r["stage"]>1),strict=True):
        for k in ("actions_hash","reward","status","steps"):assert r[k]==old[k]
        result.append(dict(id=j["id"],pct=j["pct"],sample=j["sample"],turns=r["turns"]))
    save("phases.json.gz",result)
if __name__=="__main__":
    if "--build" in sys.argv:build.build(phases=True)
    main()
