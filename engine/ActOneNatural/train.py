"""Pure-natural REP-11C arms, retaining full optimizer and sampler continuity."""
import random, time
from settings import *
from train_scale import Value, torch, F, np, learning, weight_hash, store_state, model_from, dev_panel, predict_panel, packed, natural, read_rows
BATCH=96
STEPS=32768
def path_for(arm,tag):
    if arm=="B-long" and str(tag)=="8192":return baseline()
    return MODELS/f"{arm}-{tag}.pt"
def fit(arm, nats, panel, cutoff):
    rng=random.Random(1117)
    torch.manual_seed(1117)
    model=Value().cuda()
    initial=weight_hash(model)
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.001)
    curves=[]
    step=0
    latest=path_for(arm,"latest")
    resume=latest if latest.exists() else baseline() if arm=="B-long" else None
    if resume:
        state=torch.load(resume,map_location="cuda",weights_only=False)
        assert state["initial"]==initial
        model.load_state_dict(state["model"]);opt.load_state_dict(state["optimizer"])
        rng.setstate(state["rng"]);step=state["step"]
        curves=[dict(x,arm=arm) for x in state["curves"]]
        if not latest.exists():
            store_state(path_for(arm,"best"),state)
            save(OUT/(arm+"-curve.json"),curves)
    best=min((x["score"] for x in curves),default=10.)
    while step<STEPS and time.time()<cutoff:
        begin=time.time(); losses=[]
        for _ in range(256):
            items=[];ys=[]
            for j in range(BATCH):
                r=rng.choice(nats)
                if hasattr(r,"draw"):
                    item,y=r.draw(rng)
                else:
                    item,y=(r[3],natural(r,rng)),r[4]
                items.append(item);ys.append(y)
            logits=model(*packed(items,"cuda"))
            loss=F.binary_cross_entropy_with_logits(logits,torch.tensor(ys,device="cuda",dtype=torch.float32))
            opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),2);opt.step()
            losses.append(loss.detach().item())
        step+=256
        _,_,bn,bc=predict_panel(model,panel,"cuda")
        score=(bn+bc)/2
        row=dict(arm=arm,step=step,exposures=step*96,train_bce=float(np.mean(losses)),dev_natural_bce=bn,
                 dev_group_cf_bce=bc,score=score,seconds=time.time()-begin)
        curves.append(row)
        state=dict(arm=arm,step=step,model=model.state_dict(),optimizer=opt.state_dict(),
                   rng=rng.getstate(),curves=curves,initial=initial)
        if score<best:
            store_state(path_for(arm,"best"),state);best=score
        if step in (8192,16384,32768):store_state(path_for(arm,str(step)),state)
        store_state(latest,state);save(OUT/(arm+"-curve.json"),curves)
        print(row,flush=True)
def historical_panel():
    return dev_panel(read_rows(OLD_CACHE,only_dev=True)["dev"])
def main(arm):
    if arm=="B-long":
        a=read_rows(OLD_CACHE);panel=dev_panel(a["dev"])
        b=read_rows(B_CACHE)
        rows=[r for r in a["train"]+b["train"] if r[4] is not None]
        assert len(rows)==57338
    else:
        from compact import load_training
        panel=historical_panel()
        rows=load_training(read(OUT/"scale-point.json")["increment"])
    print("loaded",len(rows),time.time(),flush=True)
    fit(arm,rows,panel,END-1080)
if __name__=="__main__":main(sys.argv[1])
