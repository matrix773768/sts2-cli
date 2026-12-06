"""Detailed per-C evidence and independent contrasts on the existing 3A samples."""
from itertools import combinations

import numpy as np

from night_portfolio_diagnosis import DOSES,estimates
from night_portfolio_paths import NAMES


def describe(roots,labels):
    from scale_portfolio_stats import Design
    indexes=list(combinations(range(len(NAMES)),2))
    cases=[]
    by_dose={k:estimates(roots,labels,k)[1]["P_tactics"] for k in DOSES}
    design=Design(roots)
    contrasts={}
    for x,y in ((64,32),(32,16),(16,8),(64,8)):
        u,v=by_dose[x],by_dose[y]
        contrasts[f"{x}-{y}"]=dict(gain=design.summary((u-v).mean(axis=1)),
                       rescued=int(((u>0)&(v==0)).sum()),added=int(((u==0)&(v>0)).sum()))
    max_streak=0
    longest=0
    for r,labels_r in zip(roots,labels,strict=True):
        select=np.asarray(labels_r[0])
        hold=np.asarray(labels_r[1])
        for i,c in enumerate(r["routes"]):
            a,b=select[i],hold[i]
            means=a[:,:,0].mean(axis=-1)
            values={}
            for j,name in enumerate(NAMES):
                v=b[j]
                values[name]=dict(mean_A=float(means[j]),mean_B=float(v[:,0].mean()),
                    deaths_B=int((v[:,0]==0).sum()),potions_B=float(v[:,1].mean()),
                    average_actions_B=float(v[:,4].mean()),max_actions_B=int(v[:,4].max()),
                    deferrals_B=int(v[:,5].sum()),opportunities_B=int(v[:,7].sum()),
                    maximum_streak_B=int(v[:,6].max()))
                max_streak=max(max_streak,values[name]["maximum_streak_B"])
                longest=max(longest,values[name]["max_actions_B"])
            pairs={}
            for j,k in indexes:
                x,y=a[j,:,0]-a[k,:,0],b[j,:,0]-b[k,:,0]
                pairs[NAMES[j]+"|"+NAMES[k]]=dict(gap_A=float(x.mean()),gap_B=float(y.mean()),
                                       se_A=float(x.std(ddof=1)/np.sqrt(len(x))),
                                       se_B=float(y.std(ddof=1)/np.sqrt(len(y))))
            cases.append(dict(id=r["id"],route=c["id"],source=r["seed"],room=r["room"],encounter=r["encounter"],
                         terminal=bool(c["endpoint"].get("terminal")),entry_policy=r["entry_teacher"],
                         at={k:NAMES[select[i,:,:k,0].mean(axis=-1).argmax()] for k in DOSES},
                         teachers=values,pairs=pairs))
    return dict(C=cases,dose_contrasts=contrasts,maximum_streak=max_streak,longest_action_tape=longest)


if __name__=="__main__":
    from night_portfolio_diagnosis import read_cases
    from night_portfolio_paths import OUT,read,save
    from night_portfolio_report import diagnosis
    result=read(OUT/"diagnosis.json")
    roots=read(OUT/"diagnosis-plan.json")["roots"]
    used,records,_,_,_=read_cases(result["files"],roots)
    assert len(used)==result["roots"]
    save(OUT/"diagnosis-details.json",describe(used,records))
    diagnosis()
    print("archived detailed paired teacher evidence",len(used),flush=True)
