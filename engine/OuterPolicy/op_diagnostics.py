"""Compare archived predictions and evaluate public ability at real Boss entries."""
from collections import defaultdict
from time import perf_counter

import numpy as np
import torch

from op_features import ProgressBV
from op_model import OVProgress, Panel
from op_paths import OUT, RAW, OV, open_pin, pin, read, save, sha
from ov_eval import calibration
from ov_features import HORIZONS, safe_state
from ov_infer import ResearchPredictor
from ov_model import Panel as LegacyPanel


def rmse(y,p):
    return float(np.sqrt(np.mean(np.square(p-y)))) if len(y) else None


def main_scores(y,mask,p):
    floors=mask[:,3]
    terminal=mask[:,4]
    win=mask[:,5]
    return dict(floors=dict(n=int(floors.sum()),rmse=rmse(y[floors,3],p[floors,3])),
                terminal_progress=dict(n=int(terminal.sum()),rmse=rmse(y[terminal,4],p[terminal,4])),
                real_win=calibration(y[win,5],p[win,5]) if win.any() else None)


@torch.inference_mode()
def predict(net,panel,growth=False):
    order=torch.arange(panel.rows,device=panel.device)
    prices=[]
    gs=[]
    targets=[]
    masks=[]
    for ix in order.split(512):
        output,delta=net(*panel.inputs(ix))
        prices.append(torch.cat((output[:,:6].sigmoid(),output[:,6:]),-1).cpu().numpy())
        if growth:
            _,_,g,eligible=panel.targets(ix)
            gs.append(delta.cpu().numpy()); targets.append(g.cpu().numpy()); masks.append(eligible.cpu().numpy())
    return (np.concatenate(prices), *(np.concatenate(x) for x in (gs,targets,masks))) if growth else (np.concatenate(prices),)


def multi_metrics(panel,head,delta,truth,keep):
    y=panel.data["y"].numpy()
    mask=panel.data["mask"].numpy()
    base=panel.data["scalars"].numpy()[:,-8:-4]
    out={}
    for i,h in enumerate(HORIZONS):
        s=mask[:,i]
        resources={}
        for j,(key,unit) in enumerate(zip(("hp","max_hp","gold","potions"),(100,100,250,4),strict=True)):
            col=6+4*i+j
            valid=mask[:,col]
            actual=y[valid,col]*unit
            resources[key]=dict(n=int(valid.sum()),model=rmse(actual,head[valid,col]*unit),persistence=rmse(actual,base[valid,j]*unit))
        growth={}
        for j,(key,unit) in enumerate(zip(("p","W","z"),(1,20,1),strict=True)):
            eligible=keep[:,i,:,j]
            g=truth[:,i,:,j][eligible]*unit
            actual=delta[:,i,:,j][eligible]*unit
            growth[key]=dict(n=int(eligible.sum()),model=rmse(g,actual),zero=rmse(g,np.zeros_like(g)))
        out[h]=dict(survival=calibration(y[s,i],head[s,i]),resources=resources,growth=growth)
    return out


def load_new(arm,build_dim):
    seal=read(OUT/"model-sealed.json")
    ck=torch.load(open_pin(seal["best"][arm]["file"]),weights_only=True,map_location="cpu")
    assert ck["freeze"]==seal["freeze"] and ck["step"]==seal["best"][arm]["step"]
    model=OVProgress(build_dim).eval()
    model.load_state_dict(ck["weights"],strict=True)
    return model


def historical():
    torch.set_num_threads(1)
    began=perf_counter()
    outputs={}
    for split in ("dev","confirm"):
        data=Panel(split,"cpu",metadata=True)
        legacy=LegacyPanel(split,"cpu")
        assert torch.equal(data.data["y"],legacy.data["y"]) and torch.equal(data.data["mask"],legacy.data["mask"])
        nets=dict(OV1=ResearchPredictor().network,Direct=load_new("Direct",data.build_dim),Growth=load_new("Growth",data.build_dim))
        predictions={name:predict(net,legacy if name=="OV1" else data,name=="Growth") for name,net in nets.items()}
        y,mask=(data.data[k].numpy() for k in ("y","mask"))
        slices=defaultdict(list)
        classes=defaultdict(list)
        for i,r in enumerate(data.metadata):
            assert "alt" not in r or not mask[i].any()
            if "alt" in r:
                classes[(r["seed"],r["step"])].append((i,r["alt"]))
                continue
            slices["all"].append(i)
            slices["epsilon/"+str(r["epsilon"])].append(i)
            slices["kind/"+r["kind"]].append(i)
            s=r["stage"]
            slices["stage/"+("early" if s<=5 else "middle" if s<=10 else "late")].append(i)
            if r.get("eligible"):
                classes[(r["seed"],r["step"])].append((i,r["actual"]))
        evidence={name:{key:main_scores(y[ix],mask[ix],pred[0][ix]) for key,ix in slices.items()}
                  for name,pred in predictions.items()}
        out=RAW/"analysis"/f"historical-{split}-predictions.npz"
        from ov_labels import store_arrays
        store_arrays(out,{name:values[0] for name,values in predictions.items()}|{
                     "delta_Growth":predictions["Growth"][1],"delta_truth":predictions["Growth"][2],"delta_mask":predictions["Growth"][3]})
        disagreement=defaultdict(lambda:dict(roots=0,win_pick_disagreements=0,mix_pick_disagreements=0))
        for items in classes.values():
            if len(items)<2:
                continue
            items.sort(key=lambda pair:pair[1])
            actual=next(i for i,_ in items if "alt" not in data.metadata[i])
            kind=data.metadata[actual]["kind"]
            idx=[i for i,_ in items]
            control=disagreement[kind]
            control["roots"]+=1
            masks=[predictions[name][0][idx,3:6] for name in ("Direct","Growth")]
            control["win_pick_disagreements"]+=int(masks[0][:,2].argmax()!=masks[1][:,2].argmax())
            control["mix_pick_disagreements"]+=int((masks[0]@np.array([1,1,2])).argmax()!=(masks[1]@np.array([1,1,2])).argmax())
        outputs[split]=dict(rows=data.rows,actual=int(mask[:,5].sum()),main=evidence,predictions=pin(out),
            growth=multi_metrics(data,*predictions["Growth"]),candidate_diagnostic=dict(disagreement),
            identity="historical OUTER-2 panel; only visited actions have labels")
    save(OUT/"historical-analysis.json",dict(data=outputs,seal=sha(OUT/"model-sealed.json"),wall_s=perf_counter()-began))
    print("historical diagnostics complete",perf_counter()-began,flush=True)


def boss():
    torch.set_num_threads(1)
    start=perf_counter()
    path=OUT/"analysis-confirm.json"
    result=read(path)
    rows=read(open_pin(result["worlds"]))
    bv=ProgressBV("cpu")
    packed=[]
    for row in rows:
        for arm,obj in row["arms"].items():
            state=obj.get("boss_public")
            if state:
                public=safe_state(state)
                assert public is not None
                packed.append((row["seed"],arm,public))
    scores=[]
    pool=defaultdict(list)
    for i in range(0,len(packed),96):
        block=packed[i:i+96]
        for (seed,arm,public),(_,query,values) in zip(block,bv.many([c for _,_,c in block]),strict=True):
            names=[bv.panel[q][0] for q in query]
            assert names[-1]==public["boss"]
            pool[arm].append(values[-1])
            scores.append(dict(seed=seed,arm=arm,encounters=names,actual_hp=public["hp"],max_hp=public["max"],values=values.tolist()))
    raw=RAW/"analysis"/"boss-entries.json.gz"
    save(raw,scores)
    summary={a:dict(n=len(values),full_then_actual_p_l_W_z=np.asarray(values,np.float64).mean(0).tolist()) for a,values in pool.items()}
    save(OUT/"boss-entries.json",dict(source=sha(path),model=read(OUT/"source-lock.json")["models"]["PROGRESS"],
         evidence=pin(raw),summary=summary,wall_s=perf_counter()-start))
    print("actual Boss spectra complete", len(scores),perf_counter()-start,flush=True)
