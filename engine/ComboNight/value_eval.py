"""Evaluate frozen and learned critics on realized natural MC and separately restored alternative outcomes."""
from study import *
from collections import defaultdict
from itertools import combinations
import encode
from statistics_value import clustered
def run(gen,names,choose):
    contract=OUT/"quiet-training-contract.json"
    if gen=="g1" and choose=="initial" and contract.exists():names=read(contract)["value_panel"]
    inv=previous.old.Inventory();encode.DATA=DATA/gen;dev=previous.old.dataset(encode.load("dev",inv,10**8))
    table=previous.old.tensor(np.array(inv.table,np.float32));groups=int(table[:,0].max())+1
    meta=dev[2];world=np.asarray([m[0] for m in meta]);bins=defaultdict(list)
    for i,(w,e,s,room,enc,hp,turn,deck,pot,belt) in enumerate(meta):
        for name in ("all","room/"+("ordinary" if room in ("Weak","Normal") else room),"potion/"+("used" if pot else "unused"),"deck/"+("small" if deck<=12 else "medium" if deck<=16 else "large"),"enc/"+enc,
                     "hp/"+("low" if hp<25 else "medium" if hp<50 else "high"),"turn/"+("early" if turn<=2 else "middle" if turn<=5 else "late")):bins[name].append(i)
    rankinv=previous.old.Inventory();rr=[];menu=[];seen={}
    for p in sorted((LOG/(gen+"-rank-dev")).glob("*.gz")):
        for m in load(p):
            rec=[]
            for o in m["options"]:
                b=o["end"];idx=None
                if not b.get("terminal"):
                    k=(m["world"],m["entry"],orjson.dumps(b))
                    if k not in seen:seen[k]=len(rr);rr.append(panel.raw_features(rankinv,b,m["deck"]))
                    idx=seen[k]
                rec.append((idx,b["hp"],o["terminal_hp"]))
            menu.append((m["world"],m["entry"],m["step"],rec))
    assert rr and menu
    t=torch.tensor(rankinv.table,dtype=torch.float32);arr=torch.zeros((len(rr),max(map(len,rr))),dtype=torch.int32)
    for i,r in enumerate(rr):arr[i,:len(r)]=torch.tensor(r)
    outcomes={};ledger={};permenu={};residual={}
    for name in names:
        model=Score().model
        if name!="old":model.load_state_dict(torch.load(MODEL/(name+".pt"),map_location="cpu",weights_only=False)["model"])
        errors=previous.old.errors(model,table,groups,dev);residual[name]=errors
        with torch.inference_mode():pred=torch.cat([model(t,x,int(t[:,0].max())+1) for x in arr.split(128)]).tolist()
        metrics=[];scored=[]
        for w,e,step,options in menu:
            value=[h if ix is None else h-pred[ix] for ix,h,y in options];hp=[o[2] for o in options];gap=[];acc=[]
            for i,j in combinations(range(len(hp)),2):
                truth=hp[i]-hp[j];guess=value[i]-value[j];gap.append(guess-truth)
                if truth:acc.append(1. if guess*truth>0 else .5 if guess==0 else 0.)
            regret=max(hp)-hp[max(range(len(hp)),key=lambda i:value[i])]
            metrics.append([float(np.mean(np.abs(gap))),regret,float(np.mean(acc)) if acc else None,float(np.mean(np.square(gap)))])
            scored.append([w,e,step,value,hp])

        summary={k:float(np.mean([r[i] for r in metrics if r[i] is not None])) for i,k in enumerate(("gap_mae","regret","rank_correct","gap_mse"))}
        summary["gap_rmse"]=summary.pop("gap_mse")**.5
        outcomes[name]=dict(natural={k:previous.old.metrics(errors[ix]) for k,ix in bins.items()},ranking=summary)
        ledger[name]=scored;permenu[name]=metrics
    old="old"
    for name in names:
        if name==old or old not in names:continue
        comparisons={"natural_mae":clustered(world,np.abs(residual[name])-np.abs(residual[old]))}
        for i,k in enumerate(("gap_mae","regret","rank_correct")):
            ix=[j for j,r in enumerate(permenu[name]) if r[i] is not None]
            comparisons[k]=clustered([menu[j][0] for j in ix],[permenu[name][j][i]-permenu[old][j][i] for j in ix])
        outcomes[name]["change_vs_frozen"]=comparisons
    choices=[k for k in names if k!="old" and not k.startswith(("v1-small","v1-mid"))]
    if choose and choices:
        cut=min(outcomes[n]["natural"]["all"]["rmse"] for n in choices)*1.02
        selected=min((n for n in choices if outcomes[n]["natural"]["all"]["rmse"]<=cut),key=lambda n:outcomes[n]["ranking"]["gap_mae"]+.25*outcomes[n]["ranking"]["regret"])
    else:selected=None
    tag=gen+"-"+choose
    dump(OUT/(tag+"-value-selection.json"),dict(models=outcomes,selected=selected,natural_C=len(meta),ranking_menus=len(menu),ranking_worlds=len(set(x[0] for x in menu))))
    dump(LOG/(tag+"-values.json.gz"),dict(meta=meta,truth=dev[1].tolist(),residual={k:v.tolist() for k,v in residual.items()},common_menus=ledger))
if __name__=="__main__":run(sys.argv[1],sys.argv[3].split(","),sys.argv[2])
