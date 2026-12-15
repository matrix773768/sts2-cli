"""Complete the held-out family fold, including every initial zero, without reselection."""
from rp_chains import *

TAG="remaining"


def settings():
    prior=HERE/"results/chains"
    slots={}
    tested=set()
    for name in ("family","contrast","rest","hits"):
        data=read(prior/(name+".json.gz"))
        for s in data["plan"]["settings"]:
            assert slots.setdefault(s["key"],s)==s
        tested.update(v["candidate"] for v in data["rows"] if v["tag"]=="family-verify")
    assert len(slots)==24 and len(tested)==10
    return [slots[k] for k in sorted(set(slots)-tested)]


if __name__=="__main__":
    check()
    verify_backend()
    if not (JOB/"chain"/TAG/"plan.json").exists():
        print(locked(TAG,settings(),[("family-verify",48)]),flush=True)
    run(TAG,int(sys.argv[1]))
