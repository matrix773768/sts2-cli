"""Independent scalar-value check on exactly the frozen generation-one continuation."""
from study import *
from statistics_value import clustered
import encode

def run():
    seal=load(OUT/"final-seal.json");selected=load(OUT/"g1-initial-value-selection.json")["selected"]
    producer=load(OUT/"g1-producer.json");assert producer["policy"]=="P"
    from production import run as collect
    collect("g1","hold",0,128,2,False)
    encode.DATA=DATA/"g1";inv=previous.old.Inventory();ds=previous.old.dataset(encode.load("hold",inv,1000000))
    tab=previous.old.tensor(np.asarray(inv.table,np.float32));groups=int(tab[:,0].max())+1
    worlds=[m[0] for m in ds[2]];res={};raw={}
    for name in ("old",selected):
        model=Score().model
        if name!="old":model.load_state_dict(torch.load(MODEL/(name+".pt"),map_location="cpu",weights_only=False)["model"])
        err=previous.old.errors(model,tab,groups,ds)
        res[name]=previous.old.metrics(err);raw[name]=err
    dump(OUT/"g1-holdout.json",dict(models=res,source_worlds=len(set(w for w,e in ds[3])),fights=len(ds[3]),C=len(worlds),
        paired_abs_error=clustered(worlds,np.abs(raw[selected])-np.abs(raw["old"])),continuation=producer["policy"],
        final_seal_sha=sha(OUT/"final-seal.json"),preselected_at=seal["epoch"]))
    dump(LOG/"g1-holdout-residuals.json.gz",dict(meta=ds[2],loss=ds[1].tolist(),residual={k:v.tolist() for k,v in raw.items()}))

if __name__=="__main__":run()
