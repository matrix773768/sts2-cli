"""Independent all-output and constant-reference checks using the frozen executable."""
from contextlib import ExitStack
from collections import Counter
from amplitude import *
from joint import Dataset,fight
from survey import script
from select_amp import read_groups

def main():
    ds=Dataset();counts=Counter();error=0.
    with ExitStack() as stack:
        nets={}
        for name,exe in [("old",BASE),("new",EXE)]:
            nets[name]=stack.enter_context(workers(exe=exe,scratch=OUT))
            for d in nets[name].dirs:shutil.copyfile(assets.verify(HEAD),d/"demand.json")
        specs=gz(OUT/"dev.json.gz")
        ss=[s for k,n in (("B",4),("C",12)) for s in sorted((x for x in specs if x["kind"]==k),key=lambda s:stable("identity",s["world"]))[:n]]
        for off in range(0,len(ss),4):
            batch=ss[off:off+4];jobs=[(s,rep,task(s,"C",rep)) for s in batch for rep in range(9)]
            for alpha,neutral in [(0.,True),(1.,False)]:
                raw=run(nets["old"],[dict(j,neutral=neutral,survey_sample=True) for _,_,j in jobs])
                new=run(nets["new"],[dict(j,alpha=alpha,survey_sample=True) for _,_,j in jobs])
                for (s,rep,j),a,b in zip(jobs,raw,new,strict=True):
                    assert a["detail"]==b["detail"] and a["boundaries"]==b["boundaries"] and a["measured"]==b["measured"]
                    counts["native_identity_"+str(alpha)]+=1
                    counts["detailed_steps_"+str(alpha)]+=len(a["detail"])
        # Preserve unpacked audit tuples from B starts for explicit probability/value/auxiliary comparisons.
        jobs=[dict(task(s,"C",i),witness=False,effect_events=False,survey=False,audit_menu=True) for s in ss if s["kind"]=="B" for i in (0,4,8)]
        for a,b in zip(run(nets["old"],jobs),run(nets["new"],[dict(j,alpha=1.) for j in jobs]),strict=True):
            assert a["menus"]==b["menus"] and a["actions_hash"]==b["actions_hash"]
            for logits,prob,values,bindings,aux in a["menus"]:
                counts["audit_candidates"]+=len(logits);counts["audit_decisions"]+=1
                counts["values"]+=len(values);counts["aux_entries"]+=len(aux)
        # Sample held historical frames only for numerical validation of the offline gap/threshold calculation.
        target=gz(OUT/"witness-scores.json.gz")
        old=gz(assets.resolve("experiment-logs/rep9d0-hp-v2/validation-certified.json.gz"))
        goals={ (g["world"],r["keys"][0],r["a"],r["l"]):r for g in old for r in g["routes"]}
        chosen=sorted((r for r in target if r["part"]=="validation"),key=lambda r:stable("numeric parity",r["group"],r["role"]))[:32]
        jobs=[];expected=[]
        for r in chosen:
            rr=goals[(r["world"],r["state"],*r["goal"])];u=ds.source("validation",rr["ep"]);ep=u["episode"]
            j=fight(u["root"],ep["policy"]["pct"],witness=True)
            for fixed in (True,False):
                jobs.append(dict(j,use_head=True,neutral=fixed,goal=r["goal"],script=script(ep,rr["i"]),survey=False))
                expected.append(([v+(0 if fixed else d) for v,d in zip(r["ref_logits"],r["delta"])],r["state"],rr["i"]))
        for j,row,(want,key,step) in zip(jobs,run(nets["old"],jobs),expected,strict=True):
            st=row["detail"][step];assert st["key"]==key and row["script_hits"]==step and len(st["logits"])==len(want)
            error=max(error,max(abs(a-b) for a,b in zip(st["logits"],want)))
            counts["witness_native_candidates"]+=len(want)
    ds.close()
    assert error<2e-4,error
    save(RESULT/"identity.json",dict(counts=counts,witness_native_max_error=error,all_equal=True))
if __name__=="__main__":main()
