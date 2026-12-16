"""Historical, paired rerun of the last battle. The first fight is forced, never resampled."""
from domain5 import *
from rp_batch5 import *
from rp_panels5 import TACT,PLAN
from rp_chain import trace_state,prefix_choice,label
from rp_tactical import validator,tp8_validate,tp8_natural_run

class LastBattle(Lab2):
    limit=96
    def begin_exchange(self,job,arm,**kw):
        assert self.limit in (96,384)
        kw["budget"]=self.limit
        return super().begin_exchange(job,arm,**kw)


def duel(t):
    gate(600000000)
    root=TACT/t["key"]
    out=root/"receipt.json.gz"
    if out.exists():
        record=read(out)
        assert t==record["assignment"]
        for b in record["pair"]:
            open_pin(b["ref"])
        return pin(out)
    if "last" not in BANK:
        BANK["last"]=LastBattle(JOB/"workers"/f"last-{os.getpid()}-{time.time_ns()}",FIX,True)
        Finalize(None,BANK["last"].close,exitpriority=5)
    lab=BANK["last"]
    proof=laboratory("trace")
    rec=old_record(t["ref"])
    w=rec["world"]
    end=w["settled"][-1]
    assert rec["verified"] and rec["identity"]==FIX and rec["seed"]==t["seed"]
    assert (int(rec["draw"][2]),rec["policy_seed"])==stream(t["tag"],t["seed"],t["index"])
    assert end["boss"]==4 and end["enc"]==t["enemy"] and end["entry"]==t["hp"]
    assert sig(w["tape"])==t["trace"]
    prefix=w["tape"][:end["entry_step"]]
    reference=extract(proof,rec)
    old=tp8_natural_run.validate_policy
    strong,code=validator()
    path=root/str(time.time_ns())
    runs=[]
    try:
        for level in [96,384]:
            tp8_natural_run.validate_policy=strong if level==384 else old
            lab.actor=t["actor"]
            lab.draw=tuple(rec["draw"])
            lab.limit=level
            r=lab.play(lab.actor,prefix_choice(w,len(prefix)),prefix)
            lab.draw=None
            a=r["world"]
            assert r["verified"] and r["status"] in ("Death","Victory") and not r["result"]["invalid"]
            accounted(r["search"],r)
            final=a["settled"][-1]
            assert a["tape"][:len(prefix)]==prefix and a["ov_fights"]==w["ov_fights"] and a["settled"][:-1]==w["settled"][:-1]
            assert all(end[k]==final[k] for k in ("before","deck","enc","entry_step","entry","boss"))
            assert all(m["step"]>=len(prefix) for m in a["search_log"])
            diag=extract(proof,r)
            assert diag["rp5_opens"]==reference["rp5_opens"]
            if level==96:
                assert trace_state(w)==trace_state(a) and diag==reference
            marks=label(r)
            assert len(marks)==2 and all(x["boss"]==i+3 for i,x in enumerate(marks))
            steps=[e for e in diag["rp5_trace"] if e["boss"]==4]
            changes=[(old_e,new_e) for old_e,new_e in zip(end["actions"],final["actions"]) if old_e!=new_e]
            assert changes or end["actions"]==final["actions"]
            runs.append(dict(level=level,trace=sig(a["tape"]),opening=sig(diag["rp5_opens"][-1]),mark=marks[-1],
                profile=r["search"],cost=r["cpu_run"]+r["cpu_proof"],proof=r["cpu_proof"],
                evidence=sig(diag),actions=steps,diverge=changes[0] if changes else None,
                ref=put5(path/f"{level}.json.gz",r),status=r["status"]))
        return put5(out,dict(assignment=t,pair=runs,validator=code,prefix=sig(prefix),cut=len(prefix)))
    except Exception:
        put5(path/"error.json",dict(source=t,limit=lab.limit,traceback=traceback.format_exc()))
        raise
    finally:
        tp8_natural_run.validate_policy=old
        lab.draw=None


if __name__=="__main__":
    verify_backend()
    items=read(PLAN)["tactical"]["entries"]
    n=int(sys.argv[1])
    preview="preview" in sys.argv
    if preview:
        items=items[:1]+items[6:7]
    refs=collect(duel,items,n,"duel",new_search=True)
    name="preview" if preview else "complete"
    print(put5(TACT/f"{name}.json.gz",dict(refs=refs,plan=pin(PLAN),code=sha(HERE/"rp_duel5.py"))))
    print([(t["assignment"]["seed"],[(v["level"],v["profile"]["transitions"],round(v["mark"]["z"],3),round(v["cost"],2)) for v in t["pair"]]) for t in (read(open_pin(r)) for r in refs[:2])])
