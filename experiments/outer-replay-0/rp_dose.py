"""Within-ancestor engineering test of nested 1/2/4 vs fresh checks. Never a panel of worlds."""
from rp_query import *
from statistics import fmean
from copy import deepcopy


def faults(item):
    proof=item["proof"]
    body=dict(proof=dict(proof,seed=item["label"]["actor"]),search_offers=item["offers"])
    case=dict(act=item["label"]["act"],tier="E")
    ok=[]
    for tag in ("quote","key","tape"):
        c=deepcopy(body)
        rec=c["proof"]
        if tag=="tape":
            rec["actions"]=[-1]*len(rec["actions"])
        else:
            if not rec["conditional_B"]:
                continue
            b=rec["conditional_B"][0]
            if tag=="key":
                b["samples"][0]["key"]^=1
            if tag=="quote":
                b["quote"]=-123456789
        try:
            validate_policy(case,c,"o96")
        except AssertionError:
            ok.append(tag)
    return ok


def run(lab,home,source,acts):
    raw=JOB/source
    r=read(raw)
    seed,w=r["seed"],r["world"]
    assert r["verified"]
    runs,tests,comparisons=[],set(),[]
    for act in acts:
        nodes=[x for x in w["rows"] if x["ov_pre"]["act"]==act and x["ov"]["kind"]=="route"]
        assert nodes
        endpoints=[nodes[len(nodes)//4],nodes[-1]]
        catalog=inspect(lab,seed,w,endpoints[0])
        assert catalog==inspect(lab,seed,w,endpoints[1])
        for enemy in catalog:
            for index in range(6):
                fold="pilot" if index<4 else "held"
                for row in endpoints:
                    check()
                    item=measure(lab,seed,w,row,enemy,index,fold)
                    if len(tests)<3:
                        tests.update(faults(item))
                    path=home/f"case-{len(runs)}.json.gz"
                    save(path,item)
                    runs.append(dict(item["label"],file=pin(path)))
            subset=runs[-12:]
            diffs=[y["exit"]-x["exit"] for x,y in zip(subset[::2],subset[1::2])]
            comparisons.append(dict(act=act,enemy=enemy,deltas=diffs,mean=[fmean(diffs[:k]) for k in (1,2,4)],
                                    held=fmean(diffs[4:])))
            print(enemy,diffs,flush=True)
    save(home/"result.json",dict(source=pin(raw),seed=seed,tests=sorted(tests),labels=runs,comparisons=comparisons))


if __name__=="__main__":
    version,tag,source,*acts=sys.argv[1:]
    home=JOB/"dose"/tag
    lab=ReplayLab(version,home/"runtime")
    try:
        run(lab,home,source,list(map(int,acts)))
    finally:
        lab.close()
