"""Lock the development-based selection before independent policy runs."""
from collections import Counter,defaultdict
from amplitude import *
from run_amp import TEMPS,format_level

def read_groups(panel):
    return [g for f in sorted((OUT/panel).glob("*.gz")) for g in gz(f)["groups"]]

def plan():
    save(RESULT/"design.json",dict(freeze="ea233694b9a36c551f64ccfca3802ff924e54256",alphas=LEVELS,reference=[0,0],
        reference_rule="constant reference at every decision; requested target updated by frozen native damage and cumulative player HP writes",
        temperature_grid=TEMPS,temperature_objective="sum squared differences in mean first multi-action entropy and mean all multi-action decision entropy (nats). B logits on B's T1.5 visits, target frozen D actual T1.5 visits. Ties choose lower T.",
        select="Among 2,4,8 choose most strict assigned goals on all 128 sampled development roots, tie smaller alpha. Include alpha 0,1,8; also 0.5 if it wins strictly over the best amplified policy and original.",
        confirm_roots=TARGET,controls="Latest greedy A, Latest sampled B T1.5, neutral residual G T1.5, dynamic s1 D T1.5, entropy-matched Latest H",
        primary="Strict assigned goal per root (9 goals). Paired worlds. Secondary directional response and unique live local frontier beyond A, separate C/win; death fails. Baselines A,B,H post-hoc fixed scores only.",
        scope="Full six-level sampling curve 128 historical and natural learning roots, greedy curve 64, shared-stream 32. Confirmation new natural fixed game worlds. Shared-stream confirmation 64.",
        shared_rng="B/H/G and all sampled alpha policies use the same stream per world and slot. Within-root intervention holds slot-zero stream across all nine goals.",
        assets={"latest":PIN,"dynamic":HEAD,"neutral":NEUTRAL}))

def entropy_stats(groups,t,temp):
    total=count=first=nfirst=0;allsteps=0
    for g in groups:
        for r in g["attempts"]:
            if r["arm"]!=t:continue
            su,n,f=r["entropy"][str(float(temp))]
            total+=su;count+=n;allsteps+=r["steps"]
            if f is not None:first+=f;nfirst+=1
    return dict(first=first/nfirst,all_multi=total/count,all_including_forced=total/allsteps,decisions=count,first_decisions=nfirst)

def choose():
    design=js(RESULT/"design.json");gg=read_groups("dev")
    assert len(gg)==128 and len(read_groups("greedy"))==64 and len(read_groups("stream-dev"))==32
    n=Counter()
    for g in gg:
        for r in g["attempts"]:
            if r["arm"].startswith("s"):n[r["arm"]]+=int(r["strict"])
    best=max((2,4,8),key=lambda a:n["s"+str(a)])
    levels=sorted({0,1,best,8}|({.5} if n["s0.5"]>max(n["s1"],n["s"+str(best)]) else set()))
    target=entropy_stats(gg,"s1",1.5)
    temps={str(t):entropy_stats(gg,"B",t) for t in TEMPS}
    def loss(m):return sum((m[k]-target[k])**2 for k in ("first","all_multi"))
    temp=min(TEMPS,key=lambda t:loss(temps[str(t)]))
    save(RESULT/"entropy-development.json",dict(reference_D=target,B_curve=temps,objective={k:loss(v) for k,v in temps.items()}))
    save(RESULT/"selection.json",dict(levels=levels,amplified=best,temperature=temp,dev_strict=n,dev_trials_per_level=9*len(gg),
        frozen_unix=time.time(),design_sha256=assets.sha(RESULT/"design.json"),dev_worlds=[g["world"] for g in gg]))
if __name__=="__main__":(plan if sys.argv[1]=="plan" else choose)()
