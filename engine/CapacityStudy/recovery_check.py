"""Independently recover optimizer, sampler and one exact next update per final arm."""
import numpy as np
import torch
from capacity_study import ARM_ORDER,OUT,POINTS,lr,read,save
from data import open_corpus,pack,transfer
from optimize import observe,rms,settings,tensor_digest
from sampling import Sampler
from study_paths import SEED
from training import do_update, restore


def main():
    settings()
    cache,_=open_corpus()
    panel,_=transfer(pack(cache,Sampler(cache,seed=SEED+1).next()),"cuda")
    last=max(n for n in POINTS if (OUT/"common"/f"{n:06}.json").exists())
    # Replay only updates that the formal authorization already includes.
    replay=max(n for n in POINTS if n<last)
    nxt,=list((OUT/"batches").glob(f"{replay+1:06}-*.json"))
    batch=read(nxt)
    manifest={}
    for arm in ARM_ORDER:
        info=read(OUT/"points"/arm/f"{replay:06}.json")
        output,states,elapsed,ident=[],[],[],[]
        for _ in range(2):
            model,opt,sampler,_,_,wall=restore(arm,cache,info)
            elapsed.append(wall)
            ids=sampler.next()
            ident.append(tensor_digest(ids))
            planned=[ids]+[sampler.next() for _ in range(batch["end"]-replay-1)]
            assert tensor_digest(np.stack(planned))==batch["sha256"]
            opt.param_groups[0]["lr"]=lr(replay+1)
            vals,_,_=do_update(model,opt,cache,ids)
            output.append(observe(model,panel,arm)[0])
            states.append({k:w.detach().clone() for k,w in model.state_dict().items()})
        assert ident[0]==ident[1]
        delta=rms(output[0]-output[1])
        weight=max(float((states[0][k]-states[1][k]).abs().max()) for k in states[0])
        assert delta<=.001 and weight<=.0001,(arm,delta,weight)
        manifest[arm]=dict(source=info["training"],restore_s=elapsed,next_batch=ident[0],panel_RMS_HP=delta,max_parameter_diff=weight)
    save(OUT/"recovery-check.json",dict(common=last,replayed_update=replay+1,arms=manifest))
    print("Common matched recovery accepted",replay+1,flush=True)


if __name__=="__main__":
    main()
