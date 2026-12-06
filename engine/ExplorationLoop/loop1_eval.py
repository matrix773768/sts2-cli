"""Fixed greedy O96 developer panels and world-clustered ability comparisons."""
from collections import Counter
from statistics import fmean
from time import perf_counter

from loop1_paths import OUT,RAW,cutoff,open_pin,pin,read,save
from loop1_play import process
from analysis_search import cluster_interval
from pipeline import digest
from search_census import rank
from shared_battle import original

PANELS=("Hard","Natural")
HARD=("Elite","Boss")


def key(e):
    return e["seed"],e["offset"]


def entry_key(e):
    j=e["job"]
    return j["seed"],len(j["prefix"])


def panel_plan():
    all_={name:original(name) for name in PANELS}
    shortlist={}
    for name,(entries,base) in all_.items():
        def order(row):
            return rank("loop1-fixed-screen",name,*entry_key(row))
        ordered=sorted(entries,key=order)
        if name=="Hard":
            groups=[[e for e in ordered if e["job"]["room"]==k][:128] for k in HARD]
            shortlist[name]=[e for pair in zip(*groups,strict=True) for e in pair]
        else:shortlist[name]=ordered[:128]
        assert all(entry_key(e) in base for e in shortlist[name])
    plan=dict(screen={name:[entry_key(e) for e in rows] for name,rows in shortlist.items()},
              full={name:len(v[0]) for name,v in all_.items()},
              rule="hashed enrollment before training; 128 per Hard room and 128 Natural")
    report=OUT/"evaluation-plan.json"
    if report.exists():assert digest(read(report))==digest(plan)
    else:save(report,plan)
    return all_,shortlist


def measure(rows,baseline,hard):
    pairs=[]
    counts=Counter()
    loss=[]
    base=[]
    wins=[]
    pots=[]
    for r in rows:
        b=baseline[key(r)]
        assert r["entry"]==b["entry"] and r["room"]==b["room"]
        pair=dict(seed=r["seed"],room=r["room"] if hard else "all",gain=r["hp"]-b["hp"])
        pairs.append(pair)
        room=r["room"]
        loss.append((room,r["entry"]-r["hp"]))
        base.append((room,b["entry"]-b["hp"]))
        wins.append((room,float(r["win"])))
        pots.append((room,r["potions"]))
        counts.update(rescue=r["win"] and not b["win"],added=b["win"] and not r["win"],
                      dead=not r["win"],base_dead=not b["win"],changed=r["actions"]!=b["actions"],
                      queries=r["search"]["queries"],deploy=r["search"]["deploy"],
                      transitions=r["search"]["steps"],candidates=r["search"]["candidates"],
                      score_calls=r["search"]["scored"],used_potions=r["potions"],base_potions=b["potions"])
    if not rows:return dict(n=0)
    def avg(col):
        return fmean(fmean(v for r,v in col if r==room) for room in HARD) if hard else fmean(v for _,v in col)
    gain,interval=cluster_interval(pairs)
    return dict(n=len(rows),gain=gain,ci95=interval,loss=avg(loss),base_loss=avg(base),win=avg(wins),
                potions=avg(pots),counts=counts,worlds=len({r["seed"] for r in rows}))


def partitions(rows,baseline,name):
    groups={name:rows}
    for k in ("Elite","Boss","Ordinary","Weak","Normal"):
        groups[k]=[x for x in rows if x["room"]==k or k=="Ordinary" and x["room"] not in HARD]
    return {k:measure(r,baseline,k=="Hard" and {q["room"] for q in r}==set(HARD)) for k,r in groups.items() if r}


def evaluate(work,policy,panels,subset,kind,deadline):
    all_u={}
    arm,gen=policy["arm"],policy["gen"]
    result_path=OUT/f"{kind}-{arm}-{gen:02}.json"
    if result_path.exists():
        x=read(result_path)
        assert x["policy"]==policy
        return x
    home=f"evaluation/{kind}/{arm}/{gen:02}"
    for name,(entries,base) in panels.items():
        if subset is not None:entries=subset[name]
        refs,clock=process(work,f"{home}/{name}",policy,entries,False,deadline)
        rows=[r for f in refs for r in read(open_pin(f))["rows"]]
        assert all(r["verified"] for r in rows)
        if policy.get("frozen_parity"):
            for r in rows:
                b=base[key(r)]
                digest_fields=(r["actions"],r["hp"],r["win"],r["potions"],r["fight"]["cs"],r["search"]["score_sha"])
                assert digest_fields==(b["actions"],b["hp"],b["win"],b["potions"],b["C"],b["scores"])
        all_u[name]=dict(expected=len(entries),verified=len(rows),files=refs,cost=clock,
                       battle_rate=len(rows)/clock["wall"],summary=partitions(rows,base,name))
    output=dict(policy=policy,panels=all_u)
    save(result_path,output)
    return output


def eligible(point):
    panels=point["panels"]
    if any(p["verified"]!=p["expected"] for p in panels.values()):return False
    hard=panels["Hard"]["summary"]["Hard"]
    nat=panels["Natural"]["summary"]["Natural"]
    ordinary=panels["Natural"]["summary"]["Ordinary"]
    return ordinary["gain"]>=-.25 and all(x["counts"]["rescue"]>=x["counts"]["added"] for x in (hard,nat))


def safety(point):
    panels=point["panels"]
    if any(p["verified"]!=p["expected"] for p in panels.values()):
        return "incomplete_greedy_evaluation"
    h=panels["Hard"]["summary"]["Hard"]
    o=panels["Natural"]["summary"]["Ordinary"]
    if h["gain"]<-5 and h["ci95"][1]<-2:return "severe_hard_hp"
    if o["gain"]<-3 and o["ci95"][1]<-1:return "severe_ordinary_hp"
    if h["counts"]["added"]-h["counts"]["rescue"]>=16:return "severe_hard_deaths"
    return None


def improve(point):
    return point["panels"]["Hard"]["summary"]["Hard"]["gain"]
