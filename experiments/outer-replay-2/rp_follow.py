"""Preselect the new winner and its exact parent before any additional conditions."""
from rp_chains import *
import rp_shuffle
from rp_shuffle_build import ISOLATED


class FixedArm(Lab2):
    def play(self,*args,**kwargs):
        self.who=self.variant
        return super().play(*args,**kwargs)


def create(tag,pairs,identity):
    spec=[]
    for key,ref in pairs:
        d=old_record(ref)
        q=point(d["world"])
        assert d["verified"] and d.get("identity",STOCK)==identity
        spec.append(dict(key=key,ref=ref,seed=d["seed"],id=identity,cut=q["step"],state=sig(q["ov_pre"])))
    print(locked(tag,spec,[(tag+"-screen",16),(tag+"-verify",48)]),flush=True)


def run_probes(tag):
    home=JOB/"chain"/tag
    path=home/"plan.json"
    plan=read(path)
    output=JOB/"credit"/tag
    if not (output/"plan.json").exists():
        put(output/"plan.json",dict(source=pin(path),n=24,fold=tag,protocol="original actor; shuffle only",
            passed=pin(JOB/"credit/probe1/passed.json"),code=sha(HERE/"rp_follow.py"),base=sha(HERE/"rp_shuffle.py")))
    files=[]
    lab=FixedArm(output/f"workers/{time.time_ns()}",chain=True,version=ISOLATED)
    rp_shuffle.CACHE=lab
    try:
        for t in plan["settings"]:
            lab.variant=t["id"]
            raw=old_record(t["ref"])
            root=output/t["key"]
            if not (root/"control/0.json").exists():
                rp_shuffle.draw(t,raw,tag,0,root/"control",control=True)
            for i in range(24):
                check()
                f=root/f"{i}.json"
                if not f.exists():
                    rp_shuffle.draw(t,raw,tag,i,root)
                files.append(pin(f))
            print(tag,t["key"],sum(read(root/f"{j}.json")["win"] for j in range(24)),flush=True)
        print(put(output/"complete.json",dict(plan=pin(output/"plan.json"),rows=files)),flush=True)
    finally:
        lab.close()
        rp_shuffle.CACHE=None


def follow(tag):
    if not (JOB/"credit"/tag/"complete.json").exists():
        run_probes(tag)
    if not (JOB/"chain"/tag/"complete.json").exists():
        run(tag,1)


def witness(name):
    ref=JOB/"witness/paired"/name/"confirmed.json"
    case=read(ref)
    tag="new-"+name
    if not (JOB/"chain"/tag/"plan.json").exists():
        t=read(open_pin(case["original"]))
        pairs=[("win",t["file"])]
        if t["origin"] is not None:
            parent=read(open_pin(case["original"]).parent/f"{t['origin']:05}.receipt.json")
            if len(parent.get("marks",[]))==2:
                pairs.append(("parent",parent["file"]))
        create(tag,pairs,FIX)
    follow(tag)


if __name__=="__main__":
    check()
    verify_backend()
    witness(sys.argv[1])
