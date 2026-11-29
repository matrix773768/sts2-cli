"""Reproduce the six main fits, recording online NLL and verifying every tensor."""
from unittest.mock import patch
import time
import fit
from data import E,read,save

def main():
    p=read(E/"freeze.json");roots=read(E/"train-roots.gz");dev=read(E/"dev-roots.gz");start=time.perf_counter()
    result={}
    original=fit.F.nll_loss
    for tag in ("broad","mixed","repeated"):
        for seed in p["fit_seeds"]:
            batches=[];curve=[];key=f"{tag}-{seed}"
            def measure(x,y):
                loss=original(x,y)
                if fit.torch.is_grad_enabled():batches.append((float(loss.detach()),len(y)))
                else:
                    curve.append(dict(train_nll=sum(v*n for v,n in batches)/sum(n for v,n in batches),dev_nll=float(loss)))
                    batches.clear()
                return loss
            archived=fit.torch.load(E/(key+".pt"),weights_only=True)
            with patch.object(fit.F,"nll_loss",measure),patch.object(fit.torch,"save"),patch.object(fit,"save"):
                model=fit.fit(tag,seed,roots,dev,p["epochs"])
            assert all(fit.torch.equal(v,archived[k]) for k,v in model.state_dict().items())
            assert [r["dev_nll"] for r in curve]==read(E/(key+"-fit.json"))["dev"]
            result[key]=curve
    save("training-curves.json",dict(seconds=time.perf_counter()-start,equal_checkpoint_tensors=True,epochs=result))
if __name__=="__main__":main()
