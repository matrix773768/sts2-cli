"""No-gradient probes of the three frozen policies on shared physical action tapes."""
from pathlib import Path
import gzip
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import time
import numpy as np
from probe_build import HERE, REPO, ROOT, LOG, BUILD, OUT, assets
sys.path.insert(0,str(HERE.parent/"TacticalBattle"))
import base
from learning import Heads, Rollout, prior, torch

def historical_jobs():
    archive=REPO/"experiments"
    old=json.load(gzip.open(archive/"m1-rep-6/mechanisms.json.gz"))[-1]["episode"]["detail"]
    main=assets.resolve("experiment-logs/rep7a-certified-v2/panel.json")
    fixture=next(x for x in json.loads(main.read_bytes()) if x["id"]=="five-card")
    states=list(assets.rows(json.loads((archive/"m1-rep-7a/manifest.json").read_bytes())))
    jobs=[dict(fixture, name="fixture",force=[step["native"] for step in old])]
    for kind in ("PerfectedStrike","Stack","Rampage"):
        root=next(r for r in states if any(c["kind"]==kind and 0<=c["cost"]<=r["board"]["energy"] for c in r["board"]["hand"]))
        jobs.append(dict(seed=root["seed"],prefix=root["prefix"],enc=root["enc"],act=root["act"],name=kind))
    return jobs

def frozen(arm):
    if arm=="REP5":
        p=base.deploy.initial()
        db,net,_,_=base.boot("B2")
        h=Heads(net);net.load_state_dict(p["model"])
    else:
        item=base.read(base.OUT/"archives.json")["arms"][arm]["latest"]
        compressed=(base.OUT/item["file"]).read_bytes()
        assert hashlib.sha256(compressed).hexdigest()==item["gzip"]
        raw=gzip.decompress(compressed)
        assert hashlib.sha256(raw).hexdigest()==item["raw"]
        p=torch.load(io.BytesIO(raw),map_location="cpu",weights_only=False)
        db,h,_,_,_=base.learner(arm,p)
    h.net.eval()
    return db,h,p["state"]["weights"]

def examine(h,arm,d,ix,src,tgt):
    trace={};hooks=[]
    def capture(name):
        def callback(_,args,out):trace.setdefault(name,[]).append(args[0].detach().clone())
        return callback
    if arm=="R3":
        for name in ("query","update","output"):
            hooks.append(getattr(h.net.memory,name).register_forward_hook(capture(name)))
        hooks.append(h.net.memory.register_forward_pre_hook(lambda _,args: trace.setdefault("entity",[]).append(args[0].clone())))
    logits=h.forward(d,torch.tensor([2],device="cuda"),1.5)[0]
    for hook in hooks:hook.remove()
    z={}
    if arm=="R3":
        for key,v in [("source_entity",trace["entity"][0][src]),("target_entity",trace["entity"][0][tgt] if tgt>=0 else torch.zeros(64,device="cuda")),
                      ("q0",trace["query"][0][ix]),("read1",trace["update"][0][ix]),("q1",trace["query"][1][ix]),
                      ("read2",trace["update"][1][ix]),("q2",trace["output"][0][ix])]:
            z[key]=v.cpu().tolist()
    else:
        for key,node in [("source",src),("target",tgt)]:
            if node>=0:z[key+"_numeric"]= (getattr(h.net,key).weight[:,64:136]@d["num"][node]).cpu().tolist()
    return logits.cpu().tolist(),(h.pred[ix].cpu().tolist() if arm!="REP5" else None),z

def study(h,arm,db,record,frame,focus):
    b=frame["board"]
    def card_of(i):
        mat=re.search(r"PlayCard \{ hand_idx: (\d+)",frame["menu"][i])
        return b["hand"][int(mat[1])]["kind"] if mat else None
    candidates=[i for i in range(record.m) if card_of(i)==focus]
    if not candidates:return None
    ix=next((i for i in candidates if "Some(1)" in frame["menu"][i]),candidates[0])
    src,tgt=map(int,frame["physical"][ix][:2])
    d=Rollout([record],"B2","cuda",True,False).select(torch.tensor([0]))
    tgt=max(-1,tgt)
    assert (src,tgt)==(int(d["src"][ix]),int(d["tgt"][ix])),(arm,focus,b["block"],src,tgt,int(d["src"][ix]),int(d["tgt"][ix]))
    native=np.asarray(frame["native_numeric"],dtype=np.float32)
    numeric=d["num"].cpu().numpy()
    np.testing.assert_allclose(native,numeric,rtol=0,atol=1e-6)
    field=14 if focus=="Stack" else 13
    offset=3*field
    base_value=float(numeric[src,offset])
    end=frame["menu"].index("EndTurn")
    competitors=[i for i in range(record.m) if i not in candidates]
    variants={}
    tests=[("observed",src,offset,base_value)]
    if numeric[src,offset+1]:tests += [("preview_"+str(v),src,offset,v/16) for v in (0,10,20,40)]
    if focus=="BodySlam":
        starts=np.r_[0,record.ends[:record.n-1]]
        player,=np.flatnonzero(record.ids[starts]==7001)
        for label,node,field,values in (("target_hp",tgt,0,(5,6,7)),("target_block",tgt,2,(0,6)),("energy",player,3,(0,1,2))):
            assert numeric[node,3*field+1]==1
            tests.extend((f"{label}_{v}",node,3*field,v/8) for v in values)
    for tag,node,column,val in tests:
        mod={**d,"num":d["num"].clone()}
        mod["num"][node,column]=val
        logits,aux,trace=examine(h,arm,mod,ix,src,tgt)
        variants[tag]=dict(logits=logits,chosen=logits[ix],vs_end=logits[ix]-logits[end],
            vs_best_other=logits[ix]-max(logits[i] for i in competitors),
            best_focus_margin=max(logits[i] for i in candidates)-max(logits[i] for i in competitors),
            rank=1+sum(x>logits[ix] for x in logits),aux=aux,trace=trace)
    err=max(abs(np.asarray(variants["observed"]["logits"])-frame["logits"]))
    assert err<0.0001,(arm,err)
    delta={}
    if "preview_40" in variants:
        a=variants["preview_0"];c=variants["preview_40"]
        delta={k:float(np.linalg.norm(np.subtract(v,a["trace"][k]))) for k,v in c["trace"].items()}
        delta.update(logit=c["chosen"]-a["chosen"],vs_end=c["vs_end"]-a["vs_end"],vs_best_other=c["vs_best_other"]-a["vs_best_other"])
    handidx=int(re.search(r"hand_idx: (\d+)",frame["menu"][ix])[1])
    raw=record.ids[(0 if src==0 else record.ends[src-1]):record.ends[src]]
    weights=record.weights[(0 if src==0 else record.ends[src-1]):record.ends[src]]
    return dict(block=b["block"],energy=b["energy"],enemy_hp=[e["hp"] for e in b["enemies"]],
        instance=b["hand"][handidx]["damage"],preview=numeric[src,offset:offset+3].tolist(),
        packed=[[int(k),float(x)] for k,x in zip(raw,weights) if 13990<=k<=13993],src=src,tgt=tgt,ix=ix,
        menu=frame["menu"],delta=delta,variants=variants,native_logit_max_error=float(err),
        numeric_rows=len(numeric),known=int(numeric[:,1::3].sum()),applicable=int(numeric[:,2::3].sum()),
        occupied=(numeric!=0).sum(0).tolist())

def main():
    jobs=historical_jobs();report={}
    run=LOG / ("numeric-"+str(time.time_ns()))
    for arm in ("REP5","R0","R3"):
        dst=run/arm;dst.mkdir(parents=True)
        db,h,digest=frozen(arm)
        for name in ("capacity.json","capacity.bin"):
            src=ROOT/"rep6b-work/confirm"/arm/name
            shutil.copyfile(src,dst/name)
        assert assets.sha(dst/"capacity.bin")==digest
        tasks=[dict(j,task="C",rng=75,sample=True,eval=False,detail=True,audit_menu=True,local=arm!="REP5",upgrade=arm!="REP5",
                    prune=True,temperature=1.5) for j in jobs]
        (dst/"jobs.json").write_text(json.dumps(tasks))
        subprocess.run([BUILD/"target/release/rep4a1.exe","collect",REPO/"experiments",dst],check=True)
        reader=prior.Reader(dst/"rollout.bin")
        mask=np.asarray([r[1] for r in db["rows"]]);metrics={}
        for j,ep in zip(jobs,json.loads((dst/"episodes.json").read_bytes())):
            assert ep["valid"]
            for n,frame in enumerate(ep["detail"]):
                record=reader.frame(mask)[1]
                if j["name"]=="fixture" and n in (5,12,13,14,15,16,19):
                    key=f"BodySlam-{n}";kind="BodySlam"
                elif j["name"]!="fixture" and n==0:key=kind=j["name"]
                else:continue
                with torch.no_grad():row=study(h,arm,db,record,frame,kind)
                if row:
                    if arm!="REP5":
                        aux=np.asarray(ep["menus"][n][4])[-6*record.m:,0].reshape(-1,6)
                        error=max(abs(aux[row["ix"]]-row["variants"]["observed"]["aux"]))
                        assert error<0.0001,(arm,key,error)
                        row["native_aux_max_error"]=float(error)
                    metrics[key]=row
        assert reader.pos==len(reader.data)
        log=dst/"activations.json";log.write_text(json.dumps(metrics,separators=(",",":")))
        compact={}
        for key,row in metrics.items():
            compact[key]={k:v for k,v in row.items() if k not in ("variants","occupied","menu")}
            compact[key]["response"]={variant:{k:v for k,v in data.items() if k not in ("trace","logits")} for variant,data in row["variants"].items() if variant=="observed" or variant.startswith("preview")}
            compact[key]["threshold_margins"]={variant:data["vs_best_other"] for variant,data in row["variants"].items() if not (variant=="observed" or variant.startswith("preview"))}
            compact[key]["action"]=row["menu"][row["ix"]]
        report[arm]=dict(weights=digest,detail=assets.entry(log),episodes=assets.entry(dst/"episodes.json"),
                         packed=assets.entry(dst/"rollout.bin"),states=compact)
    (OUT/"numeric.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":main()
