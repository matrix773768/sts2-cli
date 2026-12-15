"""Matched old and extended Legacy, prefix A-B-A, oracle, and deliberate witness faults."""
from rp_lab import *
from copy import deepcopy
import op_play


def describe(r):
    w=r["world"]
    return [r["seed"],r["status"],w["steps"], w["ov_end"]["act"], w["ov_end"]["floor"],
            r["proof"].get("stages"),round(r["total_s"],3),round(r["cpu_run"]+r["cpu_proof"],3)]


def neutral(req):
    return receipt(req,req["decision"]["base"],preview=req["preview"])


def negatives(r):
    w,proof = r["world"],r["proof"]
    passed=[]
    for key in ["victory","rp_stamps","end","steps","death"]:
        changed=deepcopy(proof["extra"])
        if key=="rp_stamps":
            changed[key][0][1]="bad"
        elif key=="end":
            changed[key]["hp"]+=1
        else:
            changed[key]=not changed[key]
        try:
            bind_end(w,proof["boundary"],changed)
        except AssertionError:
            passed.append(key)
    assert len(passed)==5
    return passed


def test(lab,root,seed):
    def play(tag,*args,**kw):
        r=lab.play(seed,*args,**kw)
        save(root/f"{tag}.json.gz",r)
        print(tag,describe(r),flush=True)
        return r
    stock=lab.bridge
    lab.bridge=op_play.Interactive(open_pin(BACKEND["legacy"]))
    try:
        old=play("old",stock=True)
    finally:
        lab.bridge.close()
        lab.bridge=stock
    a=play("A")
    w=a["world"]
    assert w["tape"][:old["world"]["steps"]]==old["world"]["tape"]
    assert old["world"]["settled"]==w["settled"][:len(old["world"]["settled"])]
    tests=negatives(a)
    bad,=lab.audit_extra.check([dict(seed=seed,act2_replay=[999999])])
    assert bad.get("failure")=="unbound action"
    tests.append("illegal")
    full=play("callback",neutral,oracle=True)
    assert full["world"]["tape"]==w["tape"]
    choices=[x for x in w["rows"] if x["ov"]["kind"] in ("card","route","rest")
             and len(x["ov"]["candidates"])>=2]
    assert choices
    selected=choices[len(choices)//2]
    step=selected["step"]
    alt=next(c["id"] for c in selected["ov"]["candidates"] if c["id"]!=selected["action"])
    def branch(req):
        if req["step"]==step:
            return receipt(req,alt,preview=req["preview"])
        return neutral(req)
    b=play("B",branch,w["tape"][:step],True)
    again=play("again",neutral,w["tape"][:step],True)
    assert b["world"]["tape"][:step+1]==w["tape"][:step]+[alt]
    assert again["world"]["tape"]==w["tape"] and again["world"]["ov_end"]==w["ov_end"]
    assert material(w,step)==material(b["world"],step)==material(again["world"],step)
    save(root/"passed.json",dict(seed=seed,negative=tests,split=step,kind=selected["ov"]["kind"],
        runs=[describe(r) for r in (old,a,full,b,again)],oracle=full["proof"]["oracle"],
        references=[pin(f) for f in sorted(root.glob("*.json.gz"))]))


if __name__=="__main__":
    version,label,seed=sys.argv[1:]
    dest=JOB/"smoke"/label
    session=ReplayLab(version,dest/"runtime")
    try:
        test(session,dest,int(seed))
    finally:
        session.close()
