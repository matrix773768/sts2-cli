"""Reproducible report figures from frozen JSON, using the existing local Matplotlib environment."""
from common import *
def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fit=read(OUT/"actor-stable-curve.json")["points"]
    fig,axes=plt.subplots(1,2,figsize=(9,3.3),layout="constrained")
    steps=[p["step"] for p in fit]
    for key,label,c in [("hand_bce","Current hand","#174a7e"),("target_ce","Conditional target","#cf721c"),("order_bce","Order","#40825b")]:
        axes[0].plot(steps,[p["dev"][key] for p in fit],label=label,color=c)
    for key,label,c in [("hand_accuracy","Card use","#174a7e"),("hand_set_exact","Full hand set","#6d4f89"),("target_accuracy","Target","#cf721c"),("order_accuracy","Order","#40825b")]:
        axes[1].plot(steps,[100*p["dev"][key] for p in fit],label=label,color=c)
    for ax,label in zip(axes,("Development loss","Accuracy (%)")):
        ax.set_xlabel("Optimizer updates");ax.set_ylabel(label);ax.legend(frameon=False);ax.grid(alpha=.18)
    fig.savefig(OUT/"actor-learning.png",dpi=160);plt.close(fig)
    path=OUT/"independent-act.json"
    if not path.is_file():return
    x=read(path);arms=[k for k in x["arms"] if k!="A"]
    fig,ax=plt.subplots(figsize=(6.6,3.3),layout="constrained")
    for i,k in enumerate(arms):
        r=x["pairs"][k+"-A"]["all"]["clear"];m=100*r["mean"];l,h=[100*t for t in r["ci95"]]
        ax.errorbar(m,i,xerr=[[m-l],[h-m]],fmt="o",color="#174a7e" if k not in ("E","F") else "#b75f18",capsize=3)
    ax.set_yticks(range(len(arms)),arms);ax.axvline(0,color="#717171",linewidth=1)
    ax.set_xlabel("Act I clear-rate difference vs A (percentage points)")
    ax.grid(axis="x",alpha=.18);fig.savefig(OUT/"independent-act-pairs.png",dpi=160);plt.close(fig)
if __name__=="__main__":main()
