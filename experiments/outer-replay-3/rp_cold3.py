"""Cold replan from verified outside decisions for every actual Victory."""
from domain3 import *
from rp_witness import verify_one
from rp_chain import read,put,pin

def certify(tag):
    h=JOB/"study"/tag
    cfg=read(h/"plan.json")
    confirmed=[]
    for spec in cfg["assign"]:
        p=h/spec["arm"]/str(spec["seed"])
        if not (p/"complete.json").exists():
            continue
        meta=read(p/"complete.json")
        for index in meta["stats"]["witness"]:
            f=p/f"{index:05}.receipt.json"
            t=read(f)
            assert t["status"]=="Victory" and t["index"]==index
            verify_one(tag,f)
            file=JOB/"witness"/tag/f'{spec["arm"]}-{spec["seed"]}-{index:05}'/"confirmed.json"
            assert read(file)["immutable"]==t["file"]
            confirmed.append(pin(file))
    if (h/"done.json").exists():
        print(put(JOB/"witness"/tag/"closed.json",dict(source=pin(h/"done.json"),rows=confirmed)))
    print(tag,len(confirmed),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    for tag in sys.argv[1:]:
        certify(tag)
