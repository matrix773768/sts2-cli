"""Critic error on its own greedy suffix. Task C pays only on fight termination."""
import math
from scale_config import *
from native_jobs import workers,run


def evaluate(tag):
    specs=gz(old_ref(OLD/"autonomy-spec.json.gz"))
    decisions={r["signature"]:r["steps"][0] for r in gz(RUN/(tag+"-decisions.json.gz"))}
    free={r["id"]:r for r in gz(RUN/(tag+"-free.json.gz"))}
    out=[]
    for s in specs:
        assert s["job"]["task"]=="C"
        r=s["route"];z=free[r["signature"]];v=decisions[r["signature"]]
        assert v["key"]==r["state"]
        out.append(dict(world=r["world"],signature=r["signature"],prediction=v["value"],actual=z["reward"],win=z["win"]))
    sample=sorted(specs,key=lambda s:stable("critic-check",s["route"]["world"]))[:32]
    err=0.;prob_error=0.;rank_differences=0
    with workers(assets.verify(weight(tag)).parent,scratch=RUN) as w:
        for off in range(0,len(sample),8):
            chunk=sample[off:off+8]
            jobs=[dict(s["job"],sample=False,eval=True,witness=False,effect_events=False,audit_menu=True) for s in chunk]
            for s,row in zip(chunk,run(w,jobs),strict=True):
                r=s["route"];sid=r["signature"];i=r["begin"]
                assert row["valid"] and row["script_hits"]==i and row["reward"]==free[sid]["reward"]
                logits,prob,values,physical,*_=row["menus"][i]
                chosen=next(k for k,p in enumerate(physical) if p[2]==s["moves"][0][1])
                err=max(err,abs(values[1]-decisions[sid]["value"]))
                prob_error=max(prob_error,abs(prob[chosen]-decisions[sid]["p"]))
                rank_differences+=int(1+sum(z>logits[chosen] for z in logits)!=decisions[sid]["rank"])
    assert err<1e-4 and prob_error<2e-5,(err,prob_error)
    delta=[r["prediction"]-r["actual"] for r in out]
    def mean(x):return sum(x)/len(x)
    stats=dict(n=len(out),native_value_parity=err,native_checked=len(sample),chosen_probability_error=prob_error,rank_disagreements=rank_differences,mean_prediction=mean([r["prediction"] for r in out]),
        mean_return=mean([r["actual"] for r in out]),bias=mean(delta),mae=mean(list(map(abs,delta))),
        rmse=math.sqrt(mean([x*x for x in delta])))
    zipout(RUN/(tag+"-critic.json.gz"),out)
    save(RUN/(tag+"-critic.json"),stats)


if __name__=="__main__":
    for tag in sys.argv[1:]:evaluate(tag)
