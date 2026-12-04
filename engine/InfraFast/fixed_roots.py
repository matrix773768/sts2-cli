"""Restore all strategies to identical physical battle entries, replay the actual chosen tapes."""
from host import HERE,OUT,job_cpu
import sys,os,time,hashlib,json
sys.path.insert(0,str(HERE.parent/"BoundaryProbe"))
import panels as p
import study,runtime_gate
def main():
    roots=p.roots("battle",4)[:24];jobs=[j for j,f in roots];assert len(roots)>=16
    rows=[]
    for rep in range(2):
        for arm in (["U","A","K1","B"] if not rep else ["B","K1","A","U"]):
            if arm in ("U","K1"):
                policy=study.Policy("A" if arm=="U" else "K1");runtime_gate.apply(policy,p.read(study.OUT/"final-seal.json"))
                run=lambda:policy.sim(jobs)
            else:
                exe,alpha,limit,probe=p.policy(arm);judge=p.Judge(p.value(),alpha)
                run=lambda:p.sim([dict(j,open=True,search=True,transition_limit=limit,probe=probe) for j in jobs],exe,None,judge)
            before=time.perf_counter();cpu=job_cpu();worlds=run();wall=time.perf_counter()-before;used=job_cpu()-cpu
            forces=[];proof=[]
            for w,(j,ref) in zip(worlds,roots):
                f,=w["settled"];assert f["entry"]==ref["entry"] and f["enc"]==ref["enc"]
                actions=[a[1] for a in f["actions"]];forces.append(dict(j,search=False,force=actions))
                proof.append([w["world"],len(j["prefix"]),f["entry"],f["hp"],f["win"],actions,f["potions"]])
            start=time.perf_counter();cpu=job_cpu()
            for want,w in zip(proof,p.sim(forces,p.wire.TEACH)):
                f,=w["settled"]
                assert want[2:]==[f["entry"],f["hp"],f["win"],[a[1] for a in f["actions"]],f["potions"]]
            rows.append(dict(arm=arm,rep=rep,wall=wall,cpu=used,audit_wall=time.perf_counter()-start,audit_cpu=job_cpu()-cpu,proof=proof,queries=sum(len(w.get("search_log",[])) for w in worlds),generation_ns=sum(m.get("generation_ns",0) for w in worlds for m in w.get("search_log",[]))))
    for arm in ["U","A","K1","B"]:assert rows[[r["arm"] for r in rows].index(arm)]["proof"]==next(r["proof"] for r in reversed(rows) if r["arm"]==arm)
    (OUT/"fixed-roots.json").write_text(json.dumps(dict(roots=[dict(seed=j["seed"],prefix=j["prefix"],enc=f["enc"],entry=f["entry"]) for j,f in roots],rows=rows)))
if __name__=="__main__":main()
