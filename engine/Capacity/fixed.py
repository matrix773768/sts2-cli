"""Repeat identical frozen experience and random permutations per candidate."""
import argparse
import pickle
from collections import defaultdict
from unittest.mock import patch

from throughput import EXE, OUT, SCRATCH, WORK, FORMS, batch, clock, model, peak, prior, trial
import json
import torch
from learner import update


def main(args):
    prior.pin(sum(prior.cores()[:args.threads]))
    torch.set_num_threads(args.threads)
    db=json.loads((WORK/"dataset.json").read_bytes())
    del db["records"]
    folder=SCRATCH/("fixture-"+args.mode)
    fixture=folder/"fixed.pkl"
    if not fixture.exists():
        opts=argparse.Namespace(mode=args.mode,label=folder.name,exe=EXE,micro=0,updates=1,threads=args.threads,fixed=True)
        trial(opts)
    output=[]
    for rep in range(args.repeats):
        with fixture.open("rb") as f:
            data,state=pickle.load(f)
        net=model(args.mode,db)
        opt=torch.optim.Adam(net.parameters(),lr=.002)
        torch.set_rng_state(state)
        audit=defaultdict(list) if rep==0 else None
        t=clock()
        if args.micro:
            metrics=update(net,opt,data,args.micro,audit,args.packed,args.unique_bags)
        else:
            with patch.object(prior,"collate",lambda rs,_:batch(rs,args.mode,FORMS)):
                metrics=prior.update(net,opt,data,args.mode)
        elapsed=clock()-t
        row=dict(wall=elapsed,metrics=metrics,peak=peak())
        output.append(row)
        if rep==0:
            from packed import Corpus,typed
            from verify_capacity import load_data
            _,panel=load_data()
            corpus=Corpus(typed(panel,FORMS,args.mode!="A2"),args.mode)
            net.eval()
            probs=[];values=[];greedy=[]
            with torch.no_grad():
                for ids in torch.arange(len(panel)).split(32):
                    d=corpus.select(ids)
                    _,lp,v,_=net(d)
                    probs.append(lp.exp());values.append(v)
                    greedy.extend(int(s.argmax()) if len(s) else -1 for s in lp.split([panel[j].m for j in ids]))
            post=dict(policy=torch.cat(probs),values=torch.cat(values),greedy=torch.tensor(greedy),
                      parameters=torch.cat([p.detach().flatten() for p in net.parameters()]))
            if args.micro==0:torch.save(post,folder/"original.pt")
            if (folder/"original.pt").exists():
                orig=torch.load(folder/"original.pt",weights_only=True)
                row["after_vs_original"]={k:(v-orig[k]).abs().max().item() for k,v in post.items()}
                row["after_vs_original"]["changed_greedy"]=int((post["greedy"]!=orig["greedy"]).sum())
        if rep==0 and args.micro:
            audit={k:torch.cat(v) for k,v in audit.items()}
            audit["parameters"]=torch.cat([p.detach().flatten() for p in net.parameters()])
            ref=folder/"ref.pt"
            if args.micro==32 and args.threads==1 and args.packed and not args.unique_bags: torch.save(audit,ref)
            if ref.exists():
                same=torch.load(ref,weights_only=True)
                row["max_abs"]={k:(v-same[k]).abs().max().item() for k,v in audit.items()}
        suffix = "-unique" if args.unique_bags else ""
        prior.save(OUT/(f"fixed-{args.mode}-{args.threads}-{args.micro}-{int(args.packed)}{suffix}.json"),output)
        print(args.mode,args.micro,elapsed,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode");p.add_argument("micro",type=int)
    p.add_argument("--threads",type=int,default=1);p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--packed",action=argparse.BooleanOptionalAction,default=True)
    p.add_argument("--unique-bags",action="store_true")
    main(p.parse_args())
