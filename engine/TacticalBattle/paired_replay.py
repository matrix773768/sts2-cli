"""Compare locked policies at identical decision points on frozen REP-5 natural fights."""
from contextlib import ExitStack
import numpy as np
from evaluate import WORK,OUT,EXE,EXP,Workers,load,dump,read,save,file_hash,run_jobs

def main():
    roots=(load(OUT/"panel.json.gz")+load(OUT/"panel-rare.json.gz"))[::10]
    locked=read(OUT/"locked.json")
    rows=[]
    with ExitStack() as stack:
        workers={}
        for arm in ("REP5","R0","R3"):
            dest=WORK/"confirm"/arm
            if arm!="REP5":assert file_hash(dest/"capacity.bin")==locked[arm]["online"]
            w=Workers(EXE,EXP.parent,dest,2)
            w.publish();stack.callback(w.close);workers[arm]=w
        for i in range(0,len(roots),4):
            part=roots[i:i+4]
            jobs=[dict(r,task="C",sample=False,rng=r["seed"],eval=True,prune=True,
                       temperature=1.5,detail=True) for r in part]
            baseline,_=run_jobs(workers["REP5"],jobs)
            moves=[[x["native"] for x in b["detail"]] for b in baseline]
            forced=[dict(j,local=True,upgrade=True,force=tape) for j,tape in zip(jobs,moves)]
            left,_=run_jobs(workers["R0"],forced)
            right,_=run_jobs(workers["R3"],forced)
            for root,b,l,r in zip(part,baseline,left,right):
                assert all(x[k]==b[k] for x in (l,r) for k in ("status","steps","actions_hash","final_hp","entry_hp"))
                for t,(ref,x,y) in enumerate(zip(b["detail"],l["detail"],r["detail"],strict=True)):
                    assert x["board"]==y["board"]==ref["board"] and x["menu"]==y["menu"]==ref["menu"]
                    assert x["native"]==y["native"]==ref["native"]
                    assert [p[2] for p in x["physical"]]==[p[2] for p in y["physical"]]==[p[2] for p in ref["physical"]]
                    p,q=np.array(x["prob"]),np.array(y["prob"])
                    assert np.isclose(p.sum(),1,atol=1e-5) and np.isclose(q.sum(),1,atol=1e-5)
                    rows.append(dict(root=root["id"],turn=t,menu_size=len(p),reference=ref["native"],
                        r0=x["physical"][int(np.argmax(x["logits"]))][2],r3=y["physical"][int(np.argmax(y["logits"]))][2],
                        total_variation=float(abs(p-q).sum()/2),p0=float(p[x["chosen"]]),p3=float(q[y["chosen"]])))
    active=[r for r in rows if r["menu_size"]>1]
    dump(OUT/"shared-decisions.json.gz",rows)
    save(OUT/"shared-decisions-summary.json",dict(roots=len(roots),worlds=len({r["seed"] for r in roots}),
        steps=len(rows),multi=len(active),greedy_agreement=np.mean([r["r0"]==r["r3"] for r in active]),
        total_variation=np.mean([r["total_variation"] for r in active]),source="frozen REP5 greedy",sampling="every tenth ordered holdout root"))

if __name__=="__main__":main()
