"""Development-only forecast, ranking and Boss query sensitivity evaluation."""
import collections
import itertools
import random
import numpy as np

from scale import ARMS, CACHE, OLD_CACHE, OLD, OUT, DATA, read, save, zipped, assets
from train_scale import checkpoint_path, model_from, read_rows
import pickle
from learning import dev_panel, probability
from evaluate import metrics, differences
from features import boss_features

def stratify(boss, floor, hp):
    return ["all","boss/"+boss,"floor/"+("0-5" if floor<5.5 else "6-10" if floor<10.5 else "11+"),
            "hp/"+("low" if hp<.4 else "mid" if hp<.75 else "high")]

def aggregate(panel, pn, pc, worlds):
    ns,labels,cs,groups = panel
    natural,cf = collections.defaultdict(list),collections.defaultdict(list)
    menu_acc, pair_acc, squared, group_bce, top, original = [],[],[],[],[],[]
    diffs = []
    unresolved = 0
    for row,p in zip(labels,pn,strict=True):
        w,b,f,h,y = row
        if w in worlds:
            for k in stratify(b,f,h):
                natural[k].append((y,p))
    for w,b,i,ys,base,_ in groups:
        if w not in worlds:
            continue
        ps = pc[i:i+len(ys)]
        known = [j for j,y in enumerate(ys) if y is not None]
        if not known:
            continue
        s = cs[i][1]
        keys = stratify(b,s[2][4]*16,s[2][2])
        for k in keys:
            cf[k].extend((ys[j],ps[j]) for j in known)
        group_bce.append(metrics([ys[j] for j in known],ps[known])["bce"])
        accuracy,errors = [],[]
        for a,k in itertools.combinations(known,2):
            y = ys[a]-ys[k]
            v = float(ps[a]-ps[k])
            errors.append((v-y)**2)
            if y:
                accuracy.append(1. if y*v>0 else .5 if v==0 else 0.)
        if accuracy:
            menu_acc.append(np.mean(accuracy))
            pair_acc.extend(accuracy)
        if errors:
            squared.append(np.mean(errors))
        j = int(np.argmax(ps))
        top.append(int(ys[j]==1))
        original.append(int(ys[base]==1))
        unresolved += int(ys[j] is None)
        diffs.append(top[-1]-original[-1])
    return dict(natural={k:metrics(*zip(*v)) for k,v in natural.items()},
                cf={k:metrics(*zip(*v)) for k,v in cf.items()}, group_bce=float(np.mean(group_bce)),
                value_difference_rmse=float(np.sqrt(np.mean(squared))), discordant_pairs=len(pair_acc),
                pair_accuracy=float(np.mean(pair_acc)),discordant_menus=len(menu_acc),menu_accuracy=float(np.mean(menu_acc)),
                top_pass=sum(top),top_unresolved=unresolved,baseline_pass=sum(original),menus=len(top),paired=differences(diffs))

def sensitivity(model, panel, new_worlds):
    _,_,cs,groups = panel
    by_boss = collections.defaultdict(list)
    for g in groups:
        if g[0] in new_worlds:
            by_boss[g[1]].append(g)
    rng = random.Random(1153)
    bosses = sorted(by_boss)
    chosen = [g for b in bosses for g in rng.sample(by_boss[b],min(32,len(by_boss[b])))]
    items = []
    for w,b,i,ys,base,site in chosen:
        for target in bosses:
            ident,moves = boss_features(target)
            for f,s in cs[i:i+len(ys)]:
                items.append((f,(*s[:3],ident,moves,s[5])))
    scores = probability(model,items,"cuda")
    all_records, change, delta, reversals = [],[],[],[]
    pos = 0
    for w,b,i,ys,base,site in chosen:
        n = len(ys)
        v = scores[pos:pos+6*n].reshape(6,n)
        pos += 6*n
        reference = v[bosses.index(b)]
        selected = int(reference.argmax())
        for t,target in enumerate(bosses):
            if target == b:continue
            change.append(int(v[t].argmax()!=selected))
            for a,k in itertools.combinations(range(n),2):
                before = float(reference[a]-reference[k])
                after = float(v[t,a]-v[t,k])
                delta.append(abs(after-before))
                reversals.append(int(before*after<0))
        all_records.append(dict(world=w,step=site,factual=b,scores=v.tolist(),top=v.argmax(axis=1).tolist()))
    return dict(menus=len(chosen),boss_order=bosses,swaps=len(change),top_switch_fraction=float(np.mean(change)),
        pair_reversal_fraction=float(np.mean(reversals)),mean_abs_pair_gap_shift=float(np.mean(delta)),
        p90_abs_pair_gap_shift=float(np.quantile(delta,.90)),max_abs_pair_gap_shift=float(np.max(delta))), all_records

def main():
    probe_ids=set(random.Random(1154).sample([w for w in range(4120000000,4120016384) if (w-4120000000)%8!=7],1024))
    old=[]
    probe=[]
    for p in sorted(OLD_CACHE.glob("*.pkl")):
        with p.open("rb") as stream:
            for r in pickle.load(stream):
                if r[1]=="dev":old.append(r)
                elif r[0] in probe_ids:probe.append(r)
    train_probe=dev_panel(probe)
    new=read_rows(CACHE,True)["dev"]
    assert len(old)==2048 and len(new)==6144
    panel=dev_panel(old+new)
    ns,labels,cs,groups=panel
    old_ids={r[0] for r in old}
    new_ids={r[0] for r in new}
    assert not old_ids & new_ids
    sets={"selection":old_ids,"additional":new_ids,"combined":old_ids|new_ids}
    historical=read(OLD/"model-index.json")["checkpoints"]
    models={f"11A-{a}":assets.verify(historical[a+"/best"]) for a in "BC"}
    models.update({f"{a}@{tag}":checkpoint_path(a,str(tag)) for a in ARMS for tag in (2048,4096,8192,"best")})
    stats,diagnostics={},{}
    for name,path in models.items():
        model=model_from(path,"cuda")
        pn=probability(model,ns,"cuda")
        pc=probability(model,cs,"cuda")
        stats[name]={part:aggregate(panel,pn,pc,worlds) for part,worlds in sets.items()}
        tns,_,tcs,_=train_probe
        stats[name]["common_train_probe"]=aggregate(train_probe,probability(model,tns,"cuda"),probability(model,tcs,"cuda"),probe_ids)
        if name.endswith("best") or name.startswith("11A-"):
            diag,records=sensitivity(model,panel,new_ids)
            p=DATA/f"boss-swaps-{name}.json.gz"
            save(p,records)
            diagnostics[name]=dict(diag,observations=assets.entry(p))
        pred=DATA/f"development-{name}.json.gz"
        save(pred,dict(natural=[[w,b,f,h,y,float(p)] for (w,b,f,h,y),p in zip(labels,pn)],
                       cf=[dict(world=w,boss=b,step=s,base=a,observed=ys,predicted=pc[i:i+len(ys)].tolist()) for w,b,i,ys,a,s in groups]))
        stats[name]["predictions"]=assets.entry(pred)
        print(name,flush=True)
    def saved_distribution(key):
        path=assets.verify(stats[key]["predictions"])
        data=zipped(path)
        return ([x[-1] for x in data["natural"] if x[0] in old_ids],
                [g["predicted"] for g in data["cf"] if g["world"] in old_ids])
    prior, prior_groups=saved_distribution("11A-C")
    replay, replay_groups=saved_distribution("C-small-long@2048")
    change=np.abs(np.asarray(prior)-np.asarray(replay))
    save(OUT/"small-reproduction.json",dict(natural_states=len(change),maximum_probability_difference=float(change.max()),
         mean_probability_difference=float(change.mean()),historical_menus=len(prior_groups),
         same_top=sum(int(np.argmax(x)==np.argmax(y)) for x,y in zip(prior_groups,replay_groups,strict=True))))
    save(OUT/"development.json",stats)
    save(OUT/"boss-sensitivity.json",diagnostics)

if __name__=="__main__":main()
