"""Evaluate every direct natural late Boss entrance, without balancing or outcome filtering."""
from evaluate import job, load, pool, run, save

def main():
    roots=[r for r in load("roots.json.gz") if r["boss"]>1 and "donor_parent" not in r]
    jobs=[job(r,h,m) for r in roots for m in (False,True) for h in (0,50,75,100)]
    with pool("latest",label="-direct") as w:out=run(w,jobs)
    for r,j in zip(out,jobs):
        assert (r["seed"],r["rng"])==(j["seed"],j["rng"]) and r["valid"]
        r.update(id=j["id"],pct=j["pct"],sample=j["sample"],stage=j["boss"],enc=j["enc"])
    save("direct.json.gz",out)
if __name__=="__main__":main()
