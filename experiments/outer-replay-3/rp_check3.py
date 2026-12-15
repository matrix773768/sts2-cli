"""Switching between actual and counterfactual play in one isolated worker."""
from domain3 import *
from rp_chain import Lab2,point,execute,trace_state,FIX,old_record,read,put,pin
from rp_probe import fixed
from rp_marks import label
from rp_counts import accounted


def probe(tag):
    h=JOB/"checks"/tag
    lab=Lab2(h/"runtime",FIX,chain=True)
    try:
        ref=read(TWO/"results/paired/cold.json")[0]["immutable"]
        d=old_record(ref)
        w=d["world"]
        assert d["identity"]==FIX
        base=trace_state(w)
        orig=[]
        controls=[]
        for k in [0,1,0]:
            if k==0:
                t=fixed(lab,d["seed"],w)
                assert t["verified"] and t["identity"]==FIX and t["status"]=="Victory"
                assert label(t)==label(d) and trace_state(t["world"])==base
                accounted(t["search"],t)
                orig.append(put(h/f"cold-{len(orig)}.json.gz",t))
                print("cold",len(orig),t["cpu_run"],t["cpu_proof"],flush=True)
            m=execute(lab,ref,FIX,"rp3-switch",k,h/str(len(controls)),d)
            accounted(m["profile"],old_record(m["ref"]))
            controls.append(m)
        a,b,c=controls
        assert a["trace"]==c["trace"]!=b["trace"]
        assert a["before"]==b["before"]==c["before"]==sig(point(w)["ov_pre"])
        assert a["bouts"]==c["bouts"] and a["key"]!=b["key"]
        assert not lab.draw
        print(put(h/"passed.json",dict(origin=ref,identity=FIX,actual=orig,controls=controls,
            hash=base,code=sha(HERE/"rp_check3.py"))),flush=True)
    finally:
        lab.close()


if __name__=="__main__":
    check()
    verify_backend()
    probe(sys.argv[1])
