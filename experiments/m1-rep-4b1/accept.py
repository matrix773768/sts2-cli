"""Full-menu native comparisons and paired warmed forward timing on resident inputs."""
from diagnose import *
from common import save, paths
from verify_capacity import load_data
from statistics import median

def summary(a):
    return dict(zip(("p50","p95","p99","max"),np.percentile(a,[50,95,99,100]).tolist()))

@torch.no_grad()
def evaluate(db,records,cpfile,mode,label,actions=None,heads=None,behavior_lp=None):
    cp=load(cpfile)
    net=network(mode,db,"cuda")
    net.load_state_dict(cp["model"])
    net.eval()
    folder=OUT/label
    net.export(folder,db)
    assert sha(folder/"capacity.bin")==cp["weights"]
    if label=="fault":
        native_rows=[json.loads(l) for l in (OUT/"latest-pred.jsonl").read_bytes().splitlines()]
    else:
        native_rows,_=native(records,folder,label,0)
    sizes=np.array([r.m for r in records])
    edges=np.r_[0,sizes.cumsum()]
    ref=np.concatenate([r["logits"] for r in native_rows])
    prob=np.concatenate([r["prob"] for r in native_rows])
    val=np.array([r["values"] for r in native_rows])
    corpus=Rollout(records,mode,"cuda",True,False)
    result={}
    for ordered in (False,True):
        err={k:[] for k in ("logit","prob","full_lp","ratio","value","selected_lp","selected_ratio","selected_value")}
        changed=[]
        timings=[]
        max_norm=0.
        for rep in range(6):
            order=np.arange(len(records))
            if rep%2:order=order[::-1].copy()
            greedy=0
            for ids in torch.tensor(order).split(768):
                idx=ids.numpy()
                d=corpus.select(ids)
                torch.cuda.synchronize()
                t=perf_counter()
                logits,lp,v,_=net(d,direct_actor=True,ordered_pool=ordered)
                torch.cuda.synchronize()
                elapsed=perf_counter()-t
                if rep:timings.append([len(idx),elapsed])
                li=logits.double().cpu().numpy()
                lp=lp.double().cpu().numpy()
                v=v.double().cpu().numpy()
                ai=np.concatenate([np.arange(edges[i],edges[i+1]) for i in idx])
                delta=lp-np.log(prob[ai])
                assert np.isfinite(delta).all() and np.isfinite(v).all() and np.isfinite(li).all()
                offsets=np.r_[0,sizes[idx].cumsum()[:-1]]
                max_norm=max(max_norm,float(abs(np.add.reduceat(np.exp(lp),offsets)-1).max()))
                for k,x in (("logit",li-ref[ai]),("prob",np.exp(lp)-prob[ai]),("full_lp",delta),("ratio",np.expm1(delta)),("value",v-val[idx])):
                    err[k].extend(np.abs(x).flatten())
                if actions is not None:
                    selected=lp[offsets+actions[idx]]-behavior_lp[idx]
                    err["selected_lp"].extend(abs(selected))
                    err["selected_ratio"].extend(abs(np.expm1(selected)))
                    err["selected_value"].extend(abs((v-val[idx])[np.arange(len(idx)),heads[idx]]))
                for i,j,n in zip(idx,offsets,sizes[idx]):
                    greedy+=int(li[j:j+n].argmax()!=np.argmax(native_rows[i]["logits"]))
            changed.append(greedy)
        entry={k:summary(x) for k,x in err.items() if x}
        entry.update(greedy_by_pass=changed,norm_max=max_norm,
            forward_states_s=sum(t[0] for t in timings)/sum(t[1] for t in timings))
        result["ordered" if ordered else "old"]=entry
        if ordered:
            assert not any(changed) and max_norm < 1e-5
            assert max(entry[k]["max"] for k in ("full_lp","value","prob","logit")) < 4e-5
            if actions is not None:assert entry["selected_lp"]["max"] < 4e-5
    return dict(records=len(records),actions=int(sizes.sum()),physical_weight=cp["weights"],
        entity_range=[min(r.n for r in records),max(r.n for r in records)],
        menu_range=[int(sizes.min()),int(sizes.max())],**result)

if __name__=="__main__":
    configure()
    db,panel=load_data()
    panel=[r for r in panel if r.m>0 and r.group=="frozen"]
    selected=pickle.loads((OUT/"selected.pkl").read_bytes())
    result={}
    for label,p,mode in [("fault",paths()["latest"],"B2"),("B-early",paths()["start"],"B2"),
            ("B-best",paths()["best"],"B2"),("B-latest",paths()["latest"],"B2"),
            ("C-early",REPO/"experiments/m1-rep-4a/C/decisions-49152.pt","C+2"),
            ("C-latest",REPO/"experiments/m1-rep-4a/C/latest.pt","C+2")]:
        if label=="fault":
            result[label]=evaluate(db,[d[1] for d in selected],p,mode,label,np.array([d[4] for d in selected]),np.array([int(d[9]=="C") for d in selected]),np.array([d[5] for d in selected]))
        else:
            result[label]=evaluate(db,panel,p,mode,label)
        save(HERE/"acceptance.json",result)
        print(label,result[label]["ordered"],flush=True)
