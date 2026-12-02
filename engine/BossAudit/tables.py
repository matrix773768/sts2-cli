"""Compute report tables from the immutable episode and inventory ledgers."""
from collections import Counter, defaultdict
import json
import math
import statistics
import numpy as np
from evaluate import load, WORK, REPO, assets, MODELS

roots=load("roots.json.gz")
inv={r["id"]:dict(v,**r) for r,v in zip(roots,load("inventory.json.gz"),strict=True)}
panel=load("latest.json.gz")
hist=load("reconstructed.json.gz")
natural=load("natural.json.gz")
ids=load("panel.json.gz")
others={m:{r["id"]:r for r in load(m+".json.gz")} for m in ("R3","combat")}
reps=defaultdict(list)
for r in panel+load("repeats.json.gz"):
    if r["pct"]==100 and r["sample"]:reps[r["id"]].append(r)
by=lambda rows,s:[x for x in rows if x["stage"]==s]
won=lambda r:r["status"]=="BattleVictory"
def p(r):
    h,m,t=r["mapped"]
    return float(np.float32(1)-np.float32(h)/np.float32(m)) if m else 0
def physical(r):
    if r["enc"]=="WATERFALL_GIANT_BOSS" and r["mapped"][1]==999999999:return 1.
    if r["enc"]!="TEST_SUBJECT_BOSS":return p(r)
    first=r["trace"][0][1][0][2]
    _,h,m=r["trace"][-1][1][0]
    cleared=first+212 if m==313 else first if m==212 else 0
    return (cleared+m-h)/(first+212+313)
def opponents(creatures):
    # Native diagnostic trace includes the whole creature arena. These four
    # companions can share the arena with the encounter roster on this build.
    return [e for e in creatures if e[0] not in {"Wuppy","Byrdpip","PaelsLegion","Osty"}]

def remain(r):return sum(e[1] for e in opponents(r["trace"][-1][1]))
def turn(r):return r["round"] if won(r) else r["mapped"][2]
def q(v,w=None):
    if not len(v):return "—"
    ix=np.argsort(v)
    w=np.array(w if w is not None else [1]*len(v))[ix]
    cs=w.cumsum()
    return "/".join(f"{float(np.asarray(v)[ix][np.searchsorted(cs,t*cs[-1])]):.1f}".removesuffix(".0") for t in (.1,.25,.5,.75,.9))
def avg(a):return np.mean(a) if len(a) else float("nan")
def rows(name,header,body):
    with (WORK/(name+".md")).open("w",encoding="utf8") as f:
        print("| "+" | ".join(header.split("|"))+" |",file=f)
        print("|"+"---|"*len(header.split("|")),file=f)
        for row in body:print("| "+" | ".join(str(x) for x in row)+" |",file=f)
def overview():
    stock=[];resources=[];conc=[];outcomes=[];before=[]
    for s in range(1,5):
        obs=by(natural,s); a=[inv[x["id"]] for x in obs]
        w=np.array([r["exposure"] for r in a])
        assert len(a)==len(set(r["id"] for r in a)) and all(x["valid"] for x in obs)
        for r,x in zip(a,obs):assert x["resources"]["hp"]==r["hp"] and x["resources"]["build"]==r["build"]
        e=sum(w)
        world=Counter()
        for r in a:world[r["seed"]]+=r["exposure"]
        direct=np.array(["donor_parent" not in r for r in a])
        stock.append([s,len(a),len(world),len(set(x["build_id"] for x in obs)),len(set(r["build"] for r in a)),
                      sum(direct),f"{100*avg(direct):.1f} / {100*np.average(direct,weights=w):.1f}",e,sum(w==0)])
        conc.append([s,q(w),f"{100*sum(sorted(w,reverse=True)[:math.ceil(.1*len(w))])/e:.1f}",
                     f"{100*max(world.values())/e:.2f}",f"{100*sum(sorted(world.values(),reverse=True)[:5])/e:.1f}",f"{e**2/sum(v**2 for v in world.values()):.1f}"])
        for mode,wt in [("根",[1]*len(w)),("曝光",w)]:
            def quant(fn):return q([fn(r) for r in a],wt)
            before.append([s,mode,quant(lambda r:r["run_hp"]),quant(lambda r:100*r["run_hp"]/r["max"])])
            resources.append([s,mode,quant(lambda r:r["hp"]),quant(lambda r:100*r["hp"]/r["max"]),quant(lambda r:r["max"]),
                       quant(lambda r:r["deck"]),quant(lambda r:100*r["up"]/r["deck"]),quant(lambda r:r["relics"]),quant(lambda r:r["potions"])])
            loss=[x for x in obs if not won(x)]
            lw=[v for v,x in zip(wt,obs) if not won(x)]
            rewards=[x["reward"] for x in obs]; mu=np.average(rewards,weights=wt)
            outcomes.append([s,mode,f"{100*np.average([won(x) for x in obs],weights=wt):.1f}",q([100*physical(x) for x in loss],lw),
                             q([turn(x) for x in loss],lw),q([remain(x) for x in loss],lw),q(rewards,wt),f"{mu:.3f}",f"{np.average((np.array(rewards)-mu)**2,weights=wt):.3f}"])
    rows("before","Boss|权重|跑局入场HP|跑局入场HP比例 %",before)
    rows("stock","Boss|入口|世界|牌组＋遗物构筑|含药水构筑|直接自然根|自然比例 % 根 / 曝光|夜训抽取|本夜零曝光根",stock)
    rows("conc","Boss|单根曝光分位点|前10%根占比 %|最大世界 %|前5世界 %|曝光有效世界数",conc)
    rows("resources","Boss|权重|首决策HP|HP比例 %|最大HP|牌数|已升级牌 %|遗物数|药水数",resources)
    rows("census","Boss|权重|胜率 %|败局伤害进度 %|败局终局回合|败局敌方剩余总HP|全体终奖|均值|方差",outcomes)

def history():
    hs=load("history.json.gz")
    out=[]
    for k in sorted(hs,key=int):
        out.append([k]+[f"{100*hs[k][f'{min(s,3)}/boss{s}']:.2f}" for s in range(1,5)])
    rows("ewma","检查点|Boss1 %|Boss2 %|Boss3 %|Boss4 %",out)
    out=[];distribution=[]
    windows=[(37,2049),(2050,4609),(4610,6657),(6658,8193)]
    for lo,hi in windows:
        tmp=[r for r in hist if lo<=r["update"]<=hi]
        out.append([f"{lo}–{hi}",", ".join(map(str,sorted(set(r["update"] for r in tmp))))]+
                   [f"{sum(map(won,part))}/{len(part)}" if (part:=by(tmp,s)) else "—" for s in range(1,5)])
    rows("hwin","更新区间|实际重放更新|Boss1 胜/场|Boss2|Boss3|Boss4",out)
    for s in range(1,5):
        a=by(hist,s);l=[x for x in a if not won(x)]
        distribution.append([s,len(a),q([100*p(x) for x in l]),q([100*physical(x) for x in l]),q([turn(x) for x in l]),q([remain(x) for x in l]),q([x["reward"] for x in a]),f"{np.var([x['reward'] for x in a]):.3f}"])
    rows("hdist","Boss|抽取场数|败局奖励映射进度 %|败局机制伤害进度 %|败局终局回合|败局剩余敌HP|全体终奖|方差",distribution)

def support():
    out=[]
    for enc in sorted(set(x["enc"] for x in natural)):
        l=[x for x in natural if x["enc"]==enc and not won(x)]
        paid=[p(x) for x in l if p(x)>0]
        mis=[x for x in l if p(x)==0 and physical(x)>0]
        out.append([enc.replace("_BOSS",""),len(l),sum(x["mapped"][1]>0 for x in l),len(paid),
                    f"{.5*min(paid):.3g}–{.5*max(paid):.4f}" if paid else "0",len(mis)])
    rows("support","遭遇|H0败局|有分母|获正进度奖|正奖范围|有机制进度但进度项为零",out)

def paired():
    out=[];deltas=[];fig=[];idx={(r["id"],r["pct"],r["sample"]):r for r in panel}
    phase_path=WORK/"phases.json.gz"
    ph={(p["id"],p["pct"],p["sample"]):p["turns"] for p in load("phases.json.gz")} if phase_path.exists() else {}
    for s in range(2,5):
        for m in [False,True]:
            base=[x for x in by(panel,s) if x["pct"]==0 and x["sample"]==m]
            for h in [0,50,75,100]:
                a=[idx[x["id"],h,m] for x in base];l=[x for x in a if not won(x)];v=[x for x in a if won(x)]
                for b,x in zip(base,a):
                    o=x["resources"];ref=b["resources"]
                    assert o["run_hp"]==max(ref["run_hp"],math.ceil(h*o["max"]/100))
                    assert all(o[k]==ref[k] for k in ("build","deck","up","relics","potions","max")) and x["valid"]
                    if o==ref:assert x["actions_hash"]==b["actions_hash"]
                    reward=(1.5 if won(x) else -1+.5*p(x))+(x["settled"][0]["hp"]-o["hp"])/o["max"]
                    assert abs(reward-x["reward"])<1e-5
                def finalturn(x):
                    if won(x) and ph:return ph[x["id"],h,m][-1][0]
                    return turn(x)
                tr=avg([finalturn(x) for x in a]); pr=100*avg([physical(x) for x in l])
                hp=avg([100*x["entry_hp"]/x["resources"]["max"] for x in a])
                fig.append(dict(stage=s,mode=int(m),x=hp,win=100*len(v)/len(a),damage=pr,turn=tr))
                out.append([s,"采样" if m else "贪心",{0:"H0",50:"H1",75:"H2",100:"H3"}[h],f"{hp:.1f}",f"{len(v)}/128 ({100*len(v)/128:.1f}%)",
                            f"{avg([x['settled'][0]['hp'] for x in a]):.2f}",f"{pr:.1f}",f"{tr:.2f}",f"{avg([finalturn(x) for x in v]):.1f}",
                            f"{avg([x['potions_used'] for x in a]):.2f}",f"{avg([x['reward'] for x in a]):.3f}"])
                if h==100:
                    worlds=defaultdict(list)
                    for b,x in zip(base,a):worlds[x["seed"]].append(int(won(x))-int(won(b)))
                    rng=np.random.default_rng(903)
                    sums=np.array([sum(v) for v in worlds.values()]); counts=np.array([len(v) for v in worlds.values()])
                    boot=rng.integers(len(sums),size=(4096,len(sums)))
                    ci=np.quantile(100*sums[boot].sum(1)/counts[boot].sum(1),[.025,.975])
                    deltas.append([s,"采样" if m else "贪心",len(worlds),sum(not won(b) and won(x) for b,x in zip(base,a)),
                                   sum(won(b) and not won(x) for b,x in zip(base,a)),f"{100*sums.sum()/len(a):+.1f}",f"{ci[0]:+.1f} 至 {ci[1]:+.1f}"])
    rows("paired","Boss|策略|条件|平均实际HP %|通过|全体结算HP|败局伤害 %|全体回合|胜局回合|耗药|全体终奖",out)
    rows("delta","Boss|策略|世界|败→胜|胜→败|H3−H0 百分点|世界聚类95%区间",deltas)

    stratified=[]
    for stage in range(2,5):
        baseline=[r for r in by(panel,stage) if not r["sample"] and r["pct"]==0]
        for quarter in range(4):
            part=[r for r in baseline if min(3,4*r["entry_hp"]//r["resources"]["max"])==quarter]
            full=[idx[r["id"],100,False] for r in part]
            stratified.append([stage,["<25%","25–<50%","50–<75%","≥75%"][quarter],len(part),sum(map(won,part)),sum(map(won,full))])
    rows("stratified","Boss|H0 首决策 HP 层|配对根|H0 贪心胜|H3 贪心胜",stratified)

    (WORK/"figure.json").write_text(json.dumps(fig),encoding="utf8")

def failed():
    out=[];encs=[];direct=[]
    for s in range(2,5):
        a=[r for r in by(panel,s) if r["pct"]==100 and not r["sample"]]
        wins8=lambda r:sum(map(won,reps[r["id"]]))
        assert all(len(reps[r["id"]])==8 for r in a)
        def rescued(r):return any(won(other[r["id"]]) for other in others.values())
        out.append([s,len(a),sum(map(won,a)),*[sum(won(other[r["id"]]) for r in a) for other in others.values()],
                    sum(not won(r) and rescued(r) for r in a),sum(not won(r) and wins8(r)>0 for r in a),
                    sum(wins8(r)==0 for r in a),sum(wins8(r)>=4 for r in a),sum(not won(r) and not wins8(r) and not rescued(r) for r in a)])
        for enc in sorted(set(x["enc"] for x in a)):
            group=[x for x in a if x["enc"]==enc];l=[x for x in group if not won(x)]
            encs.append([s,enc.replace("_BOSS",""),len(group),sum(map(won,group)),sum(wins8(r)==0 for r in group),q([turn(x) for x in l]),q([100*physical(x) for x in l])])
        n=[r for r in a if "donor_parent" not in inv[r["id"]]]
        direct.append([s,len(n),sum(won(r) for r in n),len(a)-len(n),sum(won(r) for r in a if "donor_parent" in inv[r["id"]])])
    rows("failure","Boss|根|8213胜|R3胜|5120胜|8213贪心败而历史策略胜|贪心败而采样曾胜|采样0/8根|采样≥4/8根|全部尝试均败根",out)
    rows("bossfail","Boss|遭遇|根|满血贪心胜|满血采样0/8根|贪心败局回合|贪心败局伤害 %",encs)
    rows("direct","Boss|直接自然根|H3胜|续局根|H3胜",direct)

if __name__=="__main__":
    overview();history();support();paired();failed()
