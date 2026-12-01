"""Frozen-world MC and B run-head bootstraps. Pair policy RNG replicates before inference."""
from stats import *
VALID=("Death","Victory")
def outcome(r,prefix_reward,prior_boss):
    t=r["trace"];reward=np.array([s[5] for s in t]);v=np.array([s[3] for s in t])
    assert len(t)>0 and abs(reward.sum()-r["reward"])<1e-5
    # Gamma=1. Outside GAE uses intervals ending at the next outside decision.
    ids=np.arange(len(t)) if t[0][6] else np.array([i for i,s in enumerate(t) if not s[6]])
    def boot(h):
        return reward[:h].sum()+(v[h] if h<len(t) else 0.)
    def interval(h):return boot(int(ids[h]) if h<len(ids) else len(t))
    gain=np.add.reduceat(reward,ids)
    td=gain+np.r_[v[ids[1:]],0]-v[ids]
    lam=float(v[0]+(.97**np.arange(len(td)))@td)
    return dict(q=float(reward.sum()),total=prefix_reward+reward.sum(),floor=r["floor"],act=r["act"],
        win=int(r["status"]=="Victory"),**{f"pass{k}":int(k in r["passed"] or k in prior_boss[1]) for k in range(1,5)},
        **{f"seen{k}":int(k in r["seen"] or k in prior_boss[0]) for k in range(1,5)},v=float(v[0]),one=boot(1),five=boot(min(5,len(t))),
        interval1=interval(1),interval5=interval(5),gae=lam)
def paired(a,b):
    reps=sorted(a.keys()&b.keys())
    if not reps:return None
    keys=("q","total","floor","win","pass1","pass2","pass3","pass4","one","five","interval1","interval5","gae")
    vals=[[a[i][k]-b[i][k] for k in keys] for i in reps]
    return dict(n=len(reps),**table(keys,vals))
def mean_values(z):
    keys=list(next(iter(z.values())))
    return {k:float(np.mean([v[k] for v in z.values()])) for k in keys}
def measure():
    roots=read(HERE/"roots.json")["actions"]
    source={(r["source"],r["seed"]):[] for r in roots}
    for r in roots:source[r["source"],r["seed"]].append(r)
    prior={};boss={}
    for group in ("homogeneous","greedy"):
        for r in rows(group):
            if r["arm"]=="BB" and not r["sample"]:
                for rt in source.get((group,r["seed"]),[]):
                    prior[rt["id"]]=sum(x[5] for x in r["trace"][:rt["t"]])
                    fs=[f for f in r["fights"] if f[0]<rt["t"] and f[4]>0]
                    boss[rt["id"]]=([f[4] for f in fs],[f[4] for f in fs if f[7] and f[0]+f[8]<=rt["t"]])
    allrows=defaultdict(dict);cal=defaultdict(dict);counts=defaultdict(Counter);bykey=defaultdict(Counter)
    for group in ("unforced","continuations","unforced-more","continuations-more"):
        assert (HERE/group/"budget.json").exists(),group
        for r in rows(group):
            key=(r["root_id"],r["arm"],r["forced"]);counts[group,r["arm"]][r["status"]]+=1
            bykey[key][r["status"]]+=1
            if r["forced"] is not None:assert r["trace"][0][0]==r["forced"]
            if r["root"]:
                rt=roots[r["root_id"]]
                assert r["root"]["menu"]==rt["menu"] and r["root"]["phys"]==rt["physical"]
                assert r["root"]["hp"]==rt["hp"] and r["root"]["gold"]==rt["gold"]
            assert abs(r["trace"][0][3]-roots[r["root_id"]]["critic"])<1e-6
            if r["status"] in VALID:
                z=outcome(r,prior[r["root_id"]],boss[r["root_id"]])
                bucket=(cal if group.startswith("unforced") else allrows)[key]
                assert r["rep"] not in bucket
                bucket[r["rep"]]=z
    panels=[];bycat=defaultdict(list);caldata=defaultdict(list)
    for rt in roots:
        i=rt["id"];x,y=rt["ids"];cat=rt["category"]
        item=dict(id=i,seed=rt["seed"],category=cat,actions=rt["labels"],prefix_reward=prior[i],candidates={},differences={},continuation={},calibration={})
        def status_info(arm,action):
            s=bykey[i,arm,action];n=sum(s.values());u=n-s["Death"]-s["Victory"]
            return dict(attempts=n,status=s,win_bounds=[s["Victory"]/n,(s["Victory"]+u)/n])
        for arm in ("BB","FF","CC"):
            a,b=allrows[i,arm,x],allrows[i,arm,y]
            item["candidates"][arm]=[dict(n=len(z),**status_info(arm,action),**mean_values(z)) for z,action in ((a,x),(b,y))]
            item["differences"][arm]=paired(a,b)
        for arm in ("FF","CC"):
            item["continuation"][arm]=[paired(allrows[i,arm,act],allrows[i,"BB",act]) for act in (x,y)]
        byrep=[allrows[i,arm,act] for arm,act in (("FF",x),("FF",y),("BB",x),("BB",y))]
        common=sorted(set.intersection(*(set(z) for z in byrep)))
        if common:
            vec=[byrep[0][r]["q"]-byrep[1][r]["q"]-byrep[2][r]["q"]+byrep[3][r]["q"] for r in common]
            item["interaction"]=dict(n=len(common),q=intervals(vec)[0])
        for arm in ("BB","FF"):
            z=cal[i,arm,None];a=np.array([r["q"] for r in z.values()])
            item["calibration"][arm]=dict(n=len(a),**status_info(arm,None),mc=intervals(a)[0],critic=rt["critic"],bias=float(rt["critic"]-a.mean()),mc_noise=float(a.var(ddof=1)/len(a)))
        ab=paired(cal[i,"FF",None],cal[i,"BB",None])
        item["unforced_difference"]=ab
        bycat[cat].append(item);panels.append(item)
    out={}
    for cat,rs in [*bycat.items(),("all",panels)]:
        seeds=[r["seed"] for r in rs]
        ks=[];columns=[]
        def add(k,fn,eligible=lambda r:True):
            ks.append(k);columns.append([fn(r) if eligible(r) else np.nan for r in rs])
        for arm in ("BB","FF","CC"):
            for k in ("q","total","floor","win","pass1","pass2","pass3","pass4","one","five","interval1","interval5","gae"):
                add(arm+"_"+k,lambda r:r["differences"][arm][k][0],lambda r:r["differences"][arm] is not None)
            for k in ("interval1","interval5","gae"):
                add(arm+"_"+k+"_minus_MC",lambda r:r["differences"][arm][k][0]-r["differences"][arm]["q"][0],lambda r:r["differences"][arm] is not None)
        for arm in ("FF","CC"):
            for j in range(2):add(arm+f"_gain_action{j}",lambda r:r["continuation"][arm][j]["q"][0],lambda r:r["continuation"][arm][j] is not None)
        add("interaction",lambda r:r["interaction"]["q"][0],lambda r:"interaction" in r)
        add("unforced_FF_gain",lambda r:r["unforced_difference"]["q"][0],lambda r:r["unforced_difference"] is not None)
        add("B_self_bias",lambda r:r["calibration"]["BB"]["bias"])
        add("B_self_MAE",lambda r:abs(r["calibration"]["BB"]["bias"]))
        add("B_self_MSE_less_MC_noise",lambda r:r["calibration"]["BB"]["bias"]**2-r["calibration"]["BB"]["mc_noise"])
        add("B_self_MC",lambda r:r["calibration"]["BB"]["mc"][0])
        add("B_value",lambda r:r["calibration"]["BB"]["critic"])
        comparable=lambda r:all(r["differences"][a] is not None for a in ("BB","FF"))
        add("flip",lambda r:r["differences"]["BB"]["q"][0]*r["differences"]["FF"]["q"][0]<0,comparable)
        add("supported_flip",lambda r:any(r["differences"][a]["q"][1]>0 and r["differences"][b]["q"][2]<0 for a,b in (("BB","FF"),("FF","BB"))),comparable)
        add("critic_flip",lambda r:r["differences"]["BB"]["q"][0]*r["differences"]["BB"]["interval1"][0]<0,lambda r:r["differences"]["BB"] is not None)
        matrix=np.array(columns,dtype=float).T
        masks=defaultdict(list)
        for j,key in enumerate(ks):masks[tuple(np.isfinite(matrix[:,j]))].append(j)
        estimates={};nroots={}
        for keep,indices in masks.items():
            valid=np.array(keep)
            if valid.any():
                estimates.update(table([ks[j] for j in indices],matrix[valid][:,indices],worlds=np.asarray(seeds)[valid]))
            nroots.update({ks[j]:sum(keep).item() for j in indices})
        out[cat]=dict(roots=len(rs),worlds=len(set(seeds)),valid_roots=nroots,summary=estimates)
        if len(rs)>2:out[cat]["V_MC_correlation"]=float(np.corrcoef(columns[ks.index("B_value")],columns[ks.index("B_self_MC")])[0,1])
    save(HERE/"counterfactual.json",dict(status={str(k):v for k,v in counts.items()},summary=out,roots=panels))
if __name__=="__main__":measure()
