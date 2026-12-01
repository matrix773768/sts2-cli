from run import *
import numpy as np
from itertools import chain
from collections import Counter,defaultdict
from statistics import mean
STAT_SEED=420911
def intervals(x,worlds=None,weights=None,repeat=10000):
    x=np.asarray(x,dtype=float)
    if x.ndim==1:x=x[:,None]
    w=np.ones(len(x)) if weights is None else np.asarray(weights)
    if worlds is None:worlds=np.arange(len(x))
    unique,idx=np.unique(worlds,return_inverse=True)
    sx=np.zeros((len(unique),x.shape[1]))
    sw=np.zeros(len(unique))
    np.add.at(sx,idx,x*w[:,None]);np.add.at(sw,idx,w)
    rng=np.random.default_rng(STAT_SEED)
    boot=[]
    for start in range(0,repeat,500):
        freq=rng.multinomial(len(unique),np.full(len(unique),1/len(unique)),size=min(500,repeat-start))
        boot.append((freq@sx)/(freq@sw)[:,None])
    ci=np.quantile(np.vstack(boot),[.025,.975],axis=0)
    return np.column_stack((sx.sum(0)/sw.sum(),ci.T)).tolist()
def table(keys,values,**kw):return dict(zip(keys,intervals(values,**kw)))
def panels():
    graph={}
    res={(r["group"],r["arm"],r["seed"]):r["counts"] for r in chain(rows("resources"),rows("supplement-resources"))}
    costkeys="gold_in gold_out cards_added cards_removed upgrades potion_in potion_out hp_down_in_combat hp_up_in_combat potion_used".split()
    keys=["win","death","unresolved","floor","reward","reach1","reach2","reach3",*[f"{v}{k}" for v in ("seen","pass") for k in range(1,5)],"elites","fight_count","net_fight_hp_loss",*costkeys,"corrections","end_gold"]
    for group in ("greedy","stochastic"):
        data=defaultdict(dict);stat=defaultdict(Counter);mech=defaultdict(Counter)
        for r in chain(rows(group),rows("supplement") if group=="greedy" else ()):
            arm=r["arm"];seed=r["seed"];status=r["status"];stat[arm][status]+=1
            counts=res[group,arm,seed]
            data[arm][seed]=[status=="Victory",status=="Death",status not in ("Victory","Death"),r["floor"],r["reward"],*[r["act"]>=k for k in range(1,4)],
                 *[k in r[v] for v in ("seen","passed") for k in range(1,5)],sum(f[3]=="Elite" for f in r["fights"]),len(r["fights"]),sum(f[5]-f[6] for f in r["fights"]),*counts,r["triggers"],r["gold"]]
            for d in r["diag"]:
                c=mech[arm];chosen=d["menu"][d["phys"].index(d["chosen"])]
                c["decisions_evaluated"]+=1
                if "gold" in d["tags"] and any(f"TakeReward {{ idx: {i} }}" in d["menu"] for i,s in d["rewards"] if s.startswith("Gold/")):
                    c["gold_offered_decisions"]+=1
                    for i,s in d["rewards"]:
                        if s.startswith("Gold/") and (chosen==f"SkipReward {{ idx: {i} }}" or chosen=="ProceedRewards"):
                            c["gold_abandon"]+=1;c["gold_abandon_amount"]+=int(s.split("/")[1])
                    if d["corrected"]:
                        c["gold_redirect_amount"]+=sum(int(s.split("/")[1]) for i,s in d["rewards"] if s.startswith("Gold/") and chosen==f"TakeReward {{ idx: {i} }}")
                if "rest" in d["tags"] and f"RestOption {{ idx: {d['rest'].index('Rest')} }}" in d["menu"]:
                    gap=d["max"]-d["hp"];band="full" if gap==0 else "near" if gap<=5 else "damaged"
                    c["camp_"+band]+=1
                    c["rest_"+band]+=chosen==f"RestOption {{ idx: {d['rest'].index('Rest')} }}"
                    if d["corrected"] and d["menu"][d["phys"].index(d["intended"])]==f"RestOption {{ idx: {d['rest'].index('Rest')} }}":c["rest_redirect"]+=1
                if "blood" in d["tags"]:
                    band="full" if d["max"]==d["hp"] else "damaged"
                    c["blood_offer_"+band]+=1;c["blood_use_"+band]+=d["blood"][d["phys"].index(d["chosen"])]
                    if d["corrected"] and d["blood"][d["phys"].index(d["intended"])]:c["blood_redirect"]+=1
                if "card" in d["tags"]:c["card_offer"]+=1;c["card_skip"]+=chosen=="PickCardReward { idx: None }"
                if "shop" in d["tags"]:c["shop_buy_offer"]+=1;c["shop_left"]+=chosen=="LeaveShop"
        seeds=sorted(data["BB"])
        assert all(set(z)==set(seeds) for z in data.values())
        x={k:np.array([z[s] for s in seeds]) for k,z in data.items()}
        terms={"combat_given_B":x["BF"]-x["BB"],"combat_given_F":x["FF"]-x["FB"],"outside_given_B":x["FB"]-x["BB"],"outside_given_F":x["FF"]-x["BF"],
               "interaction":x["FF"]-x["FB"]-x["BF"]+x["BB"],"FF_minus_BB":x["FF"]-x["BB"]}
        terms["combat_average"]=(terms["combat_given_B"]+terms["combat_given_F"])/2
        terms["outside_average"]=(terms["outside_given_B"]+terms["outside_given_F"])/2
        if "CC" in x:terms["corrected_minus_BB"]=x["CC"]-x["BB"]
        if "DD" in x:
            terms["combined_minus_BB"]=x["DD"]-x["BB"]
            terms["combined_minus_gold_only"]=x["DD"]-x["CC"]
        graph[group]=dict(n=len(seeds),status=stat,mechanisms=mech,
          means={k:dict(zip(keys,v.mean(0))) for k,v in x.items()},
          totals={k:dict(zip(keys,v.sum(0))) for k,v in x.items()},
          contrasts={k:table(keys,v) for k,v in terms.items()})
    save(HERE/"factorial.json",graph)
def fights():
    bank=read(HERE/"roots.json")["combat"]
    runs=defaultdict(dict)
    for r in rows("common-combat"):runs[r["root_id"]][r["arm"]]=r
    groups=defaultdict(list)
    keys=["B_win","F_win","win_diff","B_end_hp","F_end_hp","hp_diff","B_steps","F_steps","B_potions","F_potions"]
    identity=[]
    for root in bank:
        pair=runs[root["id"]];b,f=pair["BB"],pair["FF"]
        for k in ("run","board","phys","roles","encoded","hp","gold","potions","floor","act","menu"):
            assert b["root"][k]==f["root"][k],(k,root["id"])
        assert b["trace"][0][3]==f["trace"][0][3] and root["hp"]==b["root"]["hp"]
        for r in (b,f):
            assert len(r["fights"])==1 and r["fights"][0][1:6]==[root["act"],root["enc"],root["tier"],root["boss"],root["hp"]]
            assert r["status"] in ("Death","BattleVictory")
        bw=int(b["status"]=="BattleVictory");fw=int(f["status"]=="BattleVictory")
        val=[bw,fw,fw-bw,b["hp"],f["hp"],f["hp"]-b["hp"],len(b["trace"]),len(f["trace"]),b["cost"][8],f["cost"][8]]
        k=f"{root['act']}/{root['tier']}/{root['enc']}/{root['boss']}"
        for key in ("all",str(root["act"]),f"{root['act']}/{root['tier']}",k):
            groups[key].append((val,root["seed"],k,root["population"]))
        identity.append([root["id"],hashlib.sha256(json.dumps(b["root"]["run"],sort_keys=True).encode()).hexdigest(),hashlib.sha256(json.dumps(b["root"]["board"],sort_keys=True).encode()).hexdigest()])
    out={}
    for k,z in groups.items():
        vals,seeds,strata,pop=zip(*z)
        out[k]=dict(n=len(z),worlds=len(set(seeds)),stats=table(keys,vals,worlds=seeds))
        if len(set(seeds))==1:
            out[k]["stats"]={metric:[v[0],None,None] for metric,v in out[k]["stats"].items()}
        if k=="all":
            mass=Counter(strata)
            out[k]["population_weighted"]=table(keys,vals,worlds=seeds,weights=[n/mass[s] for s,n in zip(strata,pop)])
    save(HERE/"combat.json",dict(groups=out,shared_public_state=identity))
if __name__=="__main__":
    panels();fights()
