"""Target the exact failed selection and check the worker after both rejected attempts."""
from rp_readback import *


def regression(tag):
    h=JOB/"panels/development2/E/1727878897"
    ar=Archive(1727878897,"E","build3","development-v1")
    for f in sorted(h.glob("*.receipt.json")):
        d=read(f)
        body=decode(d["file"])
        replay_choices(ar,d,body["record"]["world"],body)
    cfg=read(JOB/"plans/development2.json")
    next_policy=Rollout(ar,ar.choose(),len(ar.tapes))
    folder=JOB/"reproduction"/tag
    lab=ReplayLab(cfg["version"],folder/"runtime")
    try:
        record=protected_play(lab,ar.seed,ar.arm,next_policy)
        assert not record["verified"] and record["status"]=="NativeCRejected"
        original=read(JOB/"failures/21092-1797312365220714900.json.gz")
        assert record["prefix"]==original["options"]["audit_force"]
        assert record["refusals"][0]["requests"]==original["requests"]
        again=lab.play(ar.seed)
        assert again["world"]["tape"]==ar.tapes[0] and again["verified"]
        print(put(folder/"passed.json.gz",dict(rejection=record,restored=again)))
    finally:
        lab.close()


if __name__=="__main__":
    regression(sys.argv[1])
