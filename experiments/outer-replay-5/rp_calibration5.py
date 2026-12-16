"""Retrospective diagnostics only, excluded from scoring, eligibility, advice and training."""
from rp_tables5 import *
from rp_scores5 import rankings,roster,LEARN,FIT
from rp_net5 import recover,features,resources,forward,pack,ENEMIES,torch
from rp_pick5 import RULE
from rp_design5 import RANK


def handoff(nets,row,x):
    permanent,delta,s,r=features(row["public"])
    r=resources(x["hp2"],x["cap2"],x["potions"],x["tail"],"FairyInABottle" in x["potions"])
    b,h,a,res=pack([[permanent,np.zeros_like(delta),s,r]])
    actual=ENEMIES.index(x["second"])
    assert x["second"]!=x["enemy"]
    with torch.inference_mode():
        v=torch.stack([net.core(net.build(b),net.belt(h),a,res,2)[0].sigmoid() for net in nets]).mean(0)[0]
        return float(v[actual,0]),float(v[actual,1])


def details(held,k,row,obs,obj,full):
    rank=obj["scores"][k]
    score=rank["estimate"]
    f=score["one"]
    q=score["two"]
    hits=[x for x in obs if x["first"]]
    pred=full[k]
    p=avg(x["first"] for x in obs)
    z=avg(x["z1"] for x in obs)
    z2=avg(x["z2"] for x in hits)
    z12=avg(x.get("z2",0) for x in obs)
    key=obs[0]["enemy"]
    assert all(v["enemy"]==key for v in obs)
    y=dict(held=held,seed=row["seed"],key=k,first=key,n=len(obs),wins=len(hits),p1=p,z1=z,z2=z2,z12=z12,
           p12=avg(t["win"] for t in obs),oof_p1=f[1],oof_z1=f[0],oof_z2=q[0],oof_z12=score["joint"][0],
           oof_p12=score["joint"][1],trained_p1=pred["one"][1],trained_z1=pred["one"][0],
           trained_z12=pred["joint"][0],trained_p12=pred["joint"][1],
           predicted_carry=score["paid"][0],actual_carry=avg(v["hp2"]/v["cap2"] for v in hits),
           actual_p1_with_oof_z2=p*q[0],pred_p1_with_actual_z2=(f[1]*z2 if hits else None),
           inherited_known=None,identity_known=None,p2_actual=None,index=row["index"])
    assert f[1]>0 and 0<=score["joint"][0]<=f[1]
    y.update({s:rank[s] for s in RANK[1:]})
    return y


def main():
    gate(300000000,False)
    rows=roster()
    archive=read(LEARN/"complete.json.gz")
    obs=defaultdict(list)
    for x in read(RESULTS/"model/real.json.gz"):
        obs[x["seed"],x["part"],x["key"]].append(x)
    seen=list(sorted({k for a,b,k in obs}))
    all_fit=read_ref(archive["models"][-1])
    assert all_fit["held"] is None
    nets=[recover(z) for z in all_fit["weights"]["joint"]]
    batch=pack([features(rows[k]["public"]) for k in seen])
    targets=torch.tensor([ENEMIES.index(rows[k]["enemy"]) for k in seen])
    a=forward(nets,batch,targets)
    nominal={k:{name:x[i].tolist() for name,x in a.items()} for i,k in enumerate(seen)}
    dev=read(FIT)["empirical"]
    output=[]
    for ref in archive["models"][:-1]:
        obj=read_ref(ref)
        seed=obj["held"]
        assert seed not in obj["donors"]
        models=[recover(z) for z in obj["weights"]["joint"]]
        for s,part,k in sorted(obs):
            if s!=seed:
                continue
            data=obs[s,part,k]
            assert len(data)==(8 if part=="development" else 24)
            t=details(part,k,rows[k],data,obj,nominal)
            t.update(high=int(dev[k]["metrics"]["p1"]>=.5))
            hits=[v for v in data if v["first"]]
            if hits:
                which=ENEMIES.index(hits[0]["second"])
                assert all(x["second"]==hits[0]["second"] for x in hits)
                y=[handoff(models,rows[k],x) for x in hits]
                t.update(second=hits[0]["second"],inherited_known=avg(v[0] for v in y),
                       identity_known=obj["scores"][k]["estimate"]["per_enemy"][which][0],p2_actual=avg(x["win"] for x in hits))
            output.append(t)
    assert len(output)==240
    table("model/calibration",output)
    sums=[]
    rank=[]
    for split in ("development","refresh"):
        on=[t for t in output if t["held"]==split]
        for actual in ("z1","p1","z2","z12","p12","actual_carry"):
            use=[q for q in on if q[actual] is not None]
            cols=(["predicted_carry"] if actual=="actual_carry" else
               ["oof_z2","identity_known","inherited_known"] if actual=="z2" else
               ["oof_"+actual,"trained_"+actual]+(["actual_p1_with_oof_z2"] if actual=="z12" else []))
            for col in cols:
                sums.append(dict(sample=split,actual=actual,readout=col,builds=len(use),
                       pooled=avg(r[actual] for r in use),mean_prediction=avg(r[col] for r in use),
                       world_mean=explain(use,actual)["mean"],world_forecast=explain(use,col)["mean"],
                       world_mae=explain(use,lambda x:abs(x[actual]-x[col]))["mean"],
                       **explain(use,lambda x:x[col]-x[actual])))
        for target in ("z1","p1","z2","z12","p12"):
            for model in RANK[1:]:
                sample=rankings(on,[model],[target])
                for field in ("top","rank","hit","regret"):
                    rank.append(dict(part=split,model=model,target=target,field=field,**explain(sample,field)))
        print(split,[(t["actual"],round(t["pooled"],4),round(t["mean_prediction"],4)) for t in sums if t["sample"]==split],flush=True)
    table("model/calibration_summary",sums)
    table("model/rank_summary",rank)
    seen_weak=[]
    for t in output:
        if t["held"]=="refresh" and t["high"]:
            k=t["key"]
            seen_weak.append(dict(seed=t["seed"],key=k,p1_dev=dev[k]["metrics"]["p1"],z2_dev=dev[k]["metrics"]["z2"],
                  first=t["first"],last=t.get("second"),p1=t["p1"],z2=t["z2"],z12=t["z12"],p12=t["p12"],
                  hits=t["wins"],carry=t["actual_carry"]))
    table("model/high_first",seen_weak)
    diff=[]
    for name in ("H-2040973700-00205","H-2040973700-00153"):
        item=rows[name]
        q=item["public"]
        diff.append(dict(key=name,**{k:q[k] for k in ("hp","cap","potions","tail","fairy","counters","relics","tinker_history")},
                  cards=[(t["kind"],t["level"],t["enchantments"]) for t in q["cards"]]))
    table("model/similar_builds",diff)


if __name__=="__main__":
    main()
