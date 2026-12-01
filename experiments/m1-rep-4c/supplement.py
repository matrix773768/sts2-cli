from resource import *
if __name__=="__main__":
    binary=W/"target/release/supplement.exe"
    known={(r["seed"],r["arm"]):r for r in rows("greedy") if r["seed"]<184610008 and r["arm"] in ("BB","CC")}
    stage("supplement-check",[job(s,a) for s,a in known],binary=binary)
    for r in rows("supplement-check"):
        baseline=known[r["seed"],r["arm"]]
        for key in ("trace","status","changes","fights","diag"):assert r[key]==baseline[key]
    stage("supplement",[job(s,"DD") for s in range(184610000,184610512)],binary=binary)
    ledger("supplement-resources",[dict(seed=r["seed"],tape=[x[0] for x in r["trace"]],arm="DD",floor=r["floor"],group="greedy") for r in rows("supplement")])
