"""Frozen explanatory slices at the first actual disagreement, never on outcomes."""
from os1_effects import *


def examine(tag):
    meta=read(JOB/"locksheets"/(tag+".json"))
    f=read(JOB/"forks"/(tag+".json.gz"))
    assert read(JOB/"slices.json")["note"]==sha256((HERE/"slices.md").read_bytes()).hexdigest()
    labels=[meta['raw'],tag+'-first',tag+'-later',meta['full']]
    panels=[rows(k) for k in labels]
    cohort=[s for s in panels[3] if str(s) in f["gates"] and all(p[s]["ok"] for p in panels)]
    A,B,C,D=panels
    groups={}
    sequences=[]
    eligible=Counter()
    for seed in cohort:
        g=f['gates'][str(seed)]
        r=D[seed]['first']
        assert r['first']==g['first']
        t=r["floor"]
        card=r['to_card']
        kind="add" if r['from_card']=="-" else 'skip' if card=="-" else "swap"
        keys=['most' if card=="PerfectedStrike" else "others",kind,
            "early" if t<=7 else "middle" if t<=15 else "late",f'act{r["act"]}']
        y=[p[seed]['win'] for p in panels]
        for key in keys:
            groups.setdefault(key,[]).append((seed,y))
        eligible['changed_full_again']+=int(D[seed]['overrides']>1)
        eligible['changed_later']+=int(C[seed]['overrides']>0)
        if D[seed]['overrides']==1:
            assert D[seed]["tape"]==B[seed]["tape"]
        if not C[seed]['overrides']:
            assert A[seed]["tape"]==C[seed]["tape"]
        sequences.append([seed,t,r['from_card'],card,r['act'],D[seed]['overrides'],C[seed]['overrides'],y])
    summary={}
    for key,pairs in groups.items():
        mat=np.array([x for s,x in pairs])
        a,b,c,d=mat.T
        block=np.column_stack((d-a,b-a,c-a,d-c,d-b,d-c-b+a))
        summary[key]=dict(n=len(a),totals=mat.sum(axis=0).tolist(),gain=int((d>a).sum()),loss=int((d<a).sum()),
            intervals=dict(zip(("joint","first","later","first_under_continuation","continuation_after_first","interaction"),bootstrap(block))))
    fixed(JOB/'comparisons'/(tag+"-slices.json"),dict(groups=summary,eligible=eligible,cohort=len(cohort)))
    fixed(JOB/'comparisons'/(tag+"-events.json.gz"),sequences)
    print(tag,len(cohort),eligible,[(k,r["n"],r["gain"],r["loss"]) for k,r in summary.items()])


def equivalence():
    arms=["router","cautious","mixed"]
    fixed_policies=["pair-first","pair-late","long-focus","long-value"]
    sources={"dev-"+name:rows("dev-check-"+name) for name in fixed_policies}
    sources[None]=rows("dev-raw")
    summary={}
    for policy in arms:
        compare=Counter()
        for seed,r in rows("dev-learn-"+policy).items():
            if not r['ok']:
                continue
            chosen=r["chosen"]
            if chosen in sources:
                a=sources[chosen][seed]
                if a['ok']:
                    assert r['tape']==a['tape'] and r['win']==a['win']
                    compare[chosen or "unchanged"]+=1
        summary[policy]=compare
    fixed(JOB/"bank/physical-check.json",summary)
    print(summary)


if __name__=="__main__":
    if sys.argv[1]=="equivalence":
        equivalence()
    else:
        examine(sys.argv[1])
