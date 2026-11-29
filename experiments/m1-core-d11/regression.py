"""Open D1 regression, stratified by whether D11 trained on the encounter."""
import numpy as np
import torch
from common import *
from learn import Model,features,enemies,d1,ALL
from score import score,stats,bootstrap

def main():
    rs=read(D1/"evidence/confirm-roots.gz");prior=read(D1/"evidence/confirm-predictions.gz")
    h=np.array(prior["hist"]);d=h[:,0]/h.sum(1)
    assert all(r["spec"]["encounter"] in ALL for r in rs)
    groups={"all":list(range(len(rs))),"mid":list(np.flatnonzero((d>=.2)&(d<.8))),
            "synergy":[i for i,r in enumerate(rs) if r["source"]=="synergy"]}
    for dom,encs in DOMAINS.items():
        ix=[i for i,r in enumerate(rs) if r["spec"]["encounter"] in encs]
        groups[dom]=ix;groups[dom+"/mid"]=[i for i in ix if .2<=d[i]<.8]
    tables=enemies();features_t=tuple(torch.from_numpy(v) for v in features(rs))
    rows={}
    for seed in [11,29]:
        rows[f"D1-{seed}"]=score(np.array(prior["probs"][f"broad-{seed}"]),h)
    for k in read(E/"selected.json")["receipt"]:
        ck=torch.load(E/(k+".pt"),weights_only=True)
        model=Model(ck["width"],ck["mode"],*tables);model.load_state_dict(ck["model"])
        with torch.inference_mode():p=model(*features_t).double().exp().numpy()
        rows[k]=score(p,h)
    old={k:np.mean([rows["D1-11"][k],rows["D1-29"][k]],0) for k in rows["D1-11"]}
    new={k:np.mean([v[k] for key,v in rows.items() if not key.startswith("D1")],0) for k in old}
    report={}
    for name,ix in groups.items():
        if ix:
            delta={k:(new[k]-old[k])[ix] for k in ("nll","death_mae","severe_mae","w1")}
            report[name]=dict(n=len(ix),old=stats(old,ix),new=stats(new,ix),paired=bootstrap([rs[i] for i in ix],delta))
    save(E/"open-regression.json",report)
if __name__=="__main__":main()
