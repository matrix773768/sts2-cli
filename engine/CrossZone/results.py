"""Summarize predeclared final-wall and last common sample checkpoints; seal recovery files."""
import gzip
import hashlib
import json
from pathlib import Path
import numpy as np
from verify import WORK,EXP,save
from ppo import EXE

MODES=("A","B","P2")
def paired(eval_a,eval_b):
    a=eval_a["episodes"];b=eval_b["episodes"]
    assert [r[0] for r in a]==[r[0] for r in b]
    floors=np.asarray([y[1]-x[1] for x,y in zip(a,b)])
    rng=np.random.default_rng(13371)
    intervals=np.quantile(rng.choice(floors,(10000,len(a))).mean(1),[.025,.975])
    return dict(mean_floor_difference=float(floors.mean()),interval_95=intervals.tolist(),
                higher=int((floors>0).sum()),lower=int((floors<0).sum()),same=int((floors==0).sum()))
def archive(source,target):
    raw=source.read_bytes()
    target.write_bytes(gzip.compress(raw,compresslevel=5,mtime=0))
    assert gzip.decompress(target.read_bytes())==raw
    return dict(raw_sha256=hashlib.sha256(raw).hexdigest(),compressed_bytes=target.stat().st_size)
def summarize():
    arms={m:json.loads((EXP/(m+"-curve.json")).read_bytes()) for m in MODES}
    by_n={m:{p["total"]:p["dev"] for p in arm["state"]["curve"] if "dev" in p} for m,arm in arms.items()}
    common=max(set.intersection(*(set(records) for records in by_n.values())))
    assert common>0
    result=dict(equal_optimized_decisions=common,training_seed=3137,eval_seeds=[91300000,91300031],arms={},paired={})
    end={m:a["final"] for m,a in arms.items()};matched={m:by_n[m][common] for m in MODES}
    for m,arm in arms.items():
        s=arm["state"];curve=s["curve"][1:]
        assert s.get("recovery_verified_at")==1 and s["total"]==768*s["update"]
        result["arms"][m]=dict(steps=s["total"],valid_collected=s["valid_collected"],updates=s["update"],attempts=s["attempts"],
             last_completed_update_s=curve[-1]["elapsed"],budget_s=arm["budget_s"],states_per_budget_s=s["total"]/arm["budget_s"],
             peak_behavior_value_logprob_delta=max(p["ppo"]["parity"] for p in curve),
             timings_mean_s=[float(np.mean([p[k] for p in curve])) for k in ("collection_s","learning_export_s")],
             initial=s["curve"][0]["dev"]["summary"],wall=end[m]["summary"],sample=matched[m]["summary"],
             equal_sample_time_s=next(p["elapsed"] for p in curve if p["total"]==common))
    for name,values in [("equal_wall",end),("equal_sample",matched)]:
        result["paired"][name]={f"{b}-{a}":paired(values[a],values[b]) for a,b in (("A","B"),("B","P2"),("A","P2"))}
    # One copy of the exact Rust collector and the resumable PyTorch optimizer/RNG state.
    result["archives"]={"collector":archive(EXE,EXP/"collector.exe.gz")}
    for m in MODES:
        src=WORK/("ppo-"+m)
        result["archives"][m]=archive(src/"latest.pt",EXP/(m+"-checkpoint.pt.gz"))
        result["archives"][m]["deployed_sha256"]=hashlib.sha256((src/"weights.bin").read_bytes()).hexdigest()
        if m=="P2":result["archives"][m]["extra_sha256"]=hashlib.sha256((src/"extra.bin").read_bytes()).hexdigest()
    save(EXP/"comparison.json",result)
    return arms
def plot(arms):
    from plotly.subplots import make_subplots
    import plotly.graph_objects as go
    figure=make_subplots(rows=1,cols=2,shared_yaxes=True,horizontal_spacing=.07)
    for mode,color in zip(MODES,("#37658a","#438047","#b4523b")):
        arm=arms[mode]
        points=[(p["elapsed"]/60,p["total"],p["dev"]["summary"]["floor"]) for p in arm["state"]["curve"] if "dev" in p]
        last=arm["state"]["curve"][-1]
        if last["total"]!=points[-1][1]:
            points.append((last["elapsed"]/60,last["total"],arm["final"]["summary"]["floor"]))
        wall,count,floor=zip(*points)
        for col,x in enumerate((wall,count),1):
            figure.add_trace(go.Scatter(x=x,y=floor,name="C+" if mode=="P2" else mode,
                legendgroup=mode,showlegend=col==1,mode="lines+markers",line=dict(width=1.7,color=color),
                marker=dict(size=4),hovertemplate="%{x:.2f} · mean floor %{y:.3f}<extra>%{fullData.name}</extra>"),row=1,col=col)
    figure.update_xaxes(title_text="Training time (min)",row=1,col=1)
    figure.update_xaxes(title_text="Valid decisions used by PPO",row=1,col=2)
    figure.update_yaxes(title_text="Mean floor on 32 fixed A10 seeds",row=1,col=1)
    figure.update_layout(template="plotly_white",height=460,legend=dict(orientation="h"),margin=dict(l=65,r=30,t=24,b=40))
    figure.write_html(EXP/"learning-curves.html",include_plotlyjs=True,div_id="a10-learning",config=dict(displaylogo=False,responsive=True))
if __name__=="__main__":plot(summarize())
