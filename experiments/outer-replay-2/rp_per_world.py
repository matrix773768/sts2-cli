"""Independent development follow-up. One actual loss per new world using only original HP."""
from rp_chains import *

TAG="per-world"


def representatives():
    ledger=read(JOB/"chain/all-arrivals/plan.json")
    pool=[t for t in ledger["settings"] if t["original"]=="Death" and t["inside"]]
    for seed in sorted({t["seed"] for t in pool}):
        yield min((t for t in pool if t["seed"]==seed),key=lambda t:(-t["hp"],t["key"]))


if __name__=="__main__":
    check()
    verify_backend()
    if not (JOB/"chain"/TAG/"plan.json").exists():
        print(locked(TAG,list(representatives()),[("per-world-screen",16),("per-world-verify",48)]),flush=True)
    run(TAG,int(sys.argv[1]))
