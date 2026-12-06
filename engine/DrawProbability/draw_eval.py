"""Paired matched-checkpoint and probability-stratified diagnostics."""
from collections import defaultdict
from itertools import combinations
from time import perf_counter

import numpy as np
import torch

from draw_paths import OUT, RAW, open_pin, read, save, sha
from draw_model import EXACT, REFERENCE, ProbabilityEncoder, R1P, inputs as scorer_inputs
from draw_fit import state
from general_cache import immediate_match, verified_labels
from general_fit import predict
from general_metrics import measure, ph, policy_out, quant, summary
from general_model import ResourceEncoder, make_model

NAMES=("R0","R1-E","R1-P")


def public_features(cache):
    return {k:cache[k] for k in ("common","resource","mapstate","weights","meta")}


def restore(arm,ref):
    head=R1P() if arm=="R1-P" else make_model("R1" if arm=="R1-E" else "R0")
    head.load_state_dict(state(ref)["model"])
    return head.eval()


def pair_strata(rows,pred,foldname):
    errors=defaultdict(lambda:defaultdict(list))
    choices=defaultdict(list)
    for row,values in zip(rows,pred,strict=True):
        folded=row["folds"][foldname]
        qualifying={}
        for a,v in values.items():
            law=row["detail"][a]["probability"]
            labels=ph(folded,a)
            scopes=tuple(n for n,hit in (("base_nonzero",law["base_positive"]),("exact_nonzero",law["exact_positive"]),
                                         ("explicit_draw",(law["request"] or 0)>0),("unknown_request",law["request"] is None)) if hit)
            qualifying[a]=set(scopes)
            for s in scopes:
                out=errors[s]
                out["abs"].append(v-float(labels.mean()))
                for d,c in row["det"].items():
                    truth=float((labels-ph(folded,d)).mean())
                    out["rd"].append(v-c-truth)
                    if truth:out["rd_order"].append((v-c>0)==(truth>0))
        for a,b in combinations(values,2):
            delta=values[a]-values[b]
            truth=float((ph(folded,a)-ph(folded,b)).mean())
            for s in qualifying[a]|qualifying[b]:
                out=errors[s]
                out["rr"].append(delta-truth)
                if truth:out["rr_order"].append((delta>0)==(truth>0))
        if len(values)>1:
            winner=max(values,key=values.get)
            action=policy_out(row,folded,winner)
            for s in set().union(*qualifying.values()):
                choices[s].append(action)
                if not row["det"]:choices[s+"/no_D"].append(action)
                if row.get("same_action") and "DR" in values:
                    ref=row["same_action"]
                    late="DR" if values["DR"]>values[ref] else ref
                    choices[s+"/same_action_delayed"].append(policy_out(row,folded,late,ref))
    def format_errors(v):
        return {k:quant(v[k]) for k in ("abs","rr","rd")}|{k:float(np.mean(v[k])) if v[k] else None for k in ("rr_order","rd_order")}
    return dict(errors={s:format_errors(v) for s,v in errors.items()},
                choices={s:summary(v) for s,v in choices.items()},paired=choices)


def complete_metrics(rows,pred,phase):
    return dict(aggregate=measure(rows,pred,phase),probability=pair_strata(rows,pred,phase))


@torch.inference_mode()
def specialized():
    roster=read(OUT/"panel.json")
    import general_runtime
    from general_runtime import Runtime,p
    general_runtime.RAW=RAW
    with Runtime() as rt:
        backbone=p.value().model
        backbone.load_state_dict(rt.model)
    encoders={"R1-P":ProbabilityEncoder(backbone),"old":ResourceEncoder(backbone)}
    prepared=[]
    for item in roster["results"]:
        if "proof" not in item:continue
        packet=read(open_pin(item["recipe"]))
        verified=read(open_pin(item["proof"]))
        assert verified["recipe"]==item["recipe"]
        paths=packet["paths"]
        truth=verified_labels(dict(kind="paired",folds=verified["folds"]))
        options=[q for q in paths if "context" in q]
        vectors={k:[] for k in encoders}
        details={}
        for q in options:
            name=q["id"]
            c=q["context"]
            board=c["board"]
            for arm,encoder in encoders.items():
                value=encoder.material(c,packet["deck"],[q["action"]])
                vectors[arm].append(scorer_inputs(value))
                if arm=="R1-P":
                    fact=value["facts"][0]
                    details[name]=dict(kind=q["kind"],event=q["event"],card=q["card"],source_hp=board["hp"],
                                       current_hand=len(board["hand"]),current_energy=board["energy"],
                                       probability=value["laws"][0],**{k:v for k,v in fact.items() if k!="draw_weights"})
        det={a["id"]:a["score"] for a in paths if a["family"]=="D96"}
        top=next((a["id"] for a in paths if a.get("best")),None)
        row=dict(root=packet["root"],kind="paired",detail=details,actions=details,det=det,top=top,
            folds=truth,coverage=packet["coverage"],same_action=immediate_match(paths,packet["coverage"]))
        prepared.append((row,vectors))
    return prepared


@torch.inference_mode()
def predict_panel(net,data,arm,zero=None):
    out=[]
    for row,vectors in data:
        x=vectors["R1-P" if arm=="R1-P" else "old"]
        if zero is not None:
            changed=[]
            for v in x:
                w=v[3].clone()
                w[:,:,zero]=0
                changed.append((*v[:3],w,v[4]))
            x=changed
        num=[float(net(*v)[0])*8 for v in x] if net is not None else [0.]*len(x)
        out.append({a:row["detail"][a]["source_hp"]-n for a,n in zip(row["actions"],num,strict=True)})
    return out


def research_gate(fit):
    eligible=[]
    scores=[]
    for s,v in fit["details"].items():
        if s=="0":continue
        main=v["primary"]
        recs=main["policies"]
        scores.append((recs["gate/0"]["gain"],-main["errors"]["all"]["rd"]["rmse"],-int(s)))
        for th in (0,1,2):
            row=recs[f"gate/{th}"]
            if row["change"]>=5 and row["gain"]>0 and row["rescue"]>=row["added"]:
                eligible.append((row["gain"],-main["errors"]["all"]["rd"]["rmse"],-int(s),th))
    display=-max(scores)[2]
    if not eligible:return dict(selection=None,shadow_step=display)
    _,_,s,th=max(eligible)
    return dict(selection=dict(step=-s,threshold=th),shadow_step=display)


def perturb_row(model,material,rows,normal,channel):
    altered=dict(material,weights=material["weights"].clone())
    altered["weights"][:,:,channel]=0
    moved=predict(model,altered,rows)
    diff=[abs(v-moved[i][a]) for i,values in enumerate(normal) for a,v in values.items()]
    order=sum(max(a,key=a.get)!=max(b,key=b.get) for a,b in zip(normal,moved,strict=True))
    result=complete_metrics(rows,moved,"holdout")
    return dict(mean_abs=float(np.mean(diff)),max_abs=max(diff),changed_roots=order,
                affected=sum(n>1e-6 for n in diff),holdout=result)


def contrasts(new,old):
    result={}
    for group in ("aggregate","probability"):
        aa,bb=new[group]["paired"],old[group]["paired"]
        for variant in sorted(aa.keys() & bb.keys()):
            a={v["id"]:v for v in aa[variant]}
            b={v["id"]:v for v in bb[variant]}
            if set(a)!=set(b):continue
            compared=[]
            for k,x in a.items():
                y=b[k]
                assert x["reference"]==y["reference"]
                compared.append(dict(x,gain=x["gain"]-y["gain"],move=x["chosen"]!=y["chosen"],
                    rescue=x["rescue"]-y["rescue"],added=x["added"]-y["added"],potion=x["potion"]-y["potion"]))
            result[group+"/"+variant]=summary(compared)
    return result


def run():
    torch.set_num_threads(1)
    t=perf_counter()
    fit=read(OUT/"fit.json")
    selection=research_gate(fit)
    save(OUT/"selection.json",dict(selection,fit=sha(OUT/"fit.json")))
    cov=read(OUT/"coverage.json")
    cache=state(cov["feature"])["cache"]
    dev=cache["records"]["dev"]
    inputs={"R1-P":public_features(cache),"old":public_features(state(cov["source"]))}
    base=[{a:row["detail"][a]["source_hp"] for a in row["actions"]} for row in dev]
    baseline=complete_metrics(dev,base,"holdout")
    results={}
    for s,ref in fit["points"].items():
        arms={"R1-P":ref}
        for name,q in fit["controls"].get(s,{}).items():
            arms["R1-E" if name=="R1" else name]=q
        results[s]={}
        for arm,q in arms.items():
            net=restore(arm,q)
            a=predict(net,inputs["R1-P" if arm=="R1-P" else "old"],dev)
            results[s][arm]=complete_metrics(dev,a,"holdout")
        print("same-root reevaluation",s,list(arms),flush=True)
    check=selection["selection"]
    admissible=False
    test=None
    if check:
        test=results[str(check["step"])]["R1-P"]["aggregate"]["policies"][f"gate/{check['threshold']}"]
        admissible=(test["change"]>=5 and test["gain"]>0 and test["ci"] is not None and
                    test["ci"][0]>=0 and test["rescue"]>=test["added"])
    deployment=check if admissible else dict(step=selection["shadow_step"],threshold=0)
    q=restore("R1-P",fit["points"][str(deployment["step"])])
    normal=predict(q,inputs["R1-P"],dev)
    probes={k:perturb_row(q,inputs["R1-P"],dev,normal,h) for k,h in (("reference",REFERENCE),("exact",EXACT))}
    versus_hp={s:{k:contrasts(v,baseline) for k,v in arm.items()} for s,arm in results.items()}
    save(OUT/"evaluation.json",dict(matched=results,baseline=baseline,gate=test,admitted=admissible,
          deployment=dict(deployment,weight=fit["points"][str(deployment["step"])]),probes=probes,
          versus_current_HP=versus_hp,seconds=perf_counter()-t))
    if (OUT/"panel.json").exists():
        data=specialized()
        if not data:return
        rows=[r for r,_ in data]
        points={}
        for s,old in fit["controls"].items():
            if s not in fit["points"]:continue
            armset={"R0":old["R0"],"R1-E":old["R1"],"R1-P":fit["points"][s]}
            points[s]={}
            for arm,ref in armset.items():
                net=restore(arm,ref)
                points[s][arm]=complete_metrics(rows,predict_panel(net,data,arm),"holdout")
        truth=complete_metrics(rows,predict_panel(None,data,"R0"),"holdout")
        sub=defaultdict(int)
        for r in rows:
            for v in r["detail"].values():
                sub["r_boundaries"]+=1
                sub["base_nonzero"]+=v["probability"]["base_positive"]
                sub["exact_nonzero"]+=v["probability"]["exact_positive"]
                if v["probability"]["base_positive"]:
                    sub[f"draw_remaining_energy/{v['payment_energy']}"]+=1
                    sub[f"draw_hand_size/{v['current_hand']}"]+=1
            sub["same_action_delayed"]+=r["same_action"] is not None
            sub["multiple_draw"]+=sum(v["probability"]["base_positive"] for v in r["detail"].values())>=2
        pure=predict_panel(q,data,"R1-P")
        perturb={}
        for k,h in (("reference",REFERENCE),("exact",EXACT)):
            filtered=predict_panel(q,data,"R1-P",zero=h)
            diff=[abs(v-filtered[i][a]) for i,r in enumerate(pure) for a,v in r.items()]
            perturb[k]=dict(mean_abs=float(np.mean(diff)),max_abs=max(diff),affected=sum(x>1e-6 for x in diff),
                 changed_roots=sum(max(a,key=a.get)!=max(b,key=b.get) for a,b in zip(pure,filtered,strict=True)),
                 holdout=complete_metrics(rows,filtered,"holdout"))
        save(OUT/"draw-panel-eval.json",dict(roots=len(rows),worlds=len({r["root"]["seed"] for r in rows}),
             scopes=dict(sub),matched=points,baseline=truth,probes=perturb,
             versus_current_HP={s:{k:contrasts(v,truth) for k,v in arms.items()} for s,arms in points.items()}))


if __name__=="__main__":run()
