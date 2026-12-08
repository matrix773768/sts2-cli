"""Known-positive and counterfactual encoding checks for the fixed BV64 graph."""
from argparse import ArgumentParser
from collections import defaultdict
from time import perf_counter

import numpy as np
import torch

from bv_paths import OUT, PRIOR, read, save, sha
from bv_features import Codec, payload, slug
from enemy_features import ENEMY_NUM, ENEMY_TOK, MOVE_NUM, STAT_NUM, query, registry
from model_bv import BV64, derived, objective
from semantics import make_records, resolve_record

CHECKED={0:("DarkEmbraceCard","FeelNoPain","BurningPact","CorruptionCard","Rupture","Hemokinesis",
            "Bloodletting","Offering","PerfectedStrike","PommelStrike","Whirlwind"),
         1:("RedSkull","Shuriken","CharonsAshes"),2:("SwiftPotion","EnergyPotion","BlockPotion","FairyInABottle")}


def fixtures():
    teams=read(PRIOR/"build-plan-formal.json.gz")["builds"]
    codec=Codec()
    base=teams[0]["record"]["source"]
    enc=teams[0]["encounters"]["ordinary"]
    original=codec.add_build(base)
    invert=codec.add_build(dict(base,deck=list(reversed(base["deck"])),relics=list(reversed(base["relics"]))))
    changed=[dict(c) for c in base["deck"]]
    changed[0]["level"]+=1
    changed[0]["variables"]=[["Cards",3]]
    upgraded=codec.add_build(dict(base,deck=changed))
    repeat=codec.add_build(dict(base,deck=base["deck"]+[base["deck"][0]]))
    hidden=codec.add_build(dict(base,seed=2,world=400001,hidden_order=["unknown"],start_hand="unknown"))
    assert tuple(codec.builds[hidden])==tuple(codec.builds[original])
    balanced=codec.add_query(base,enc,"full",base["max"],"ordinary")
    context=codec.add_query(base,enc,"actual",base["max"],"ordinary")
    low=codec.add_query(base,enc,"actual",1,"ordinary")
    other=codec.add_query(base,teams[0]["encounters"]["boss"],"full",base["max"],"boss")
    tags,nums,roster=query(enc)
    altered=nums.copy()
    altered[:,STAT_NUM:STAT_NUM+2*MOVE_NUM]=np.c_[nums[:,STAT_NUM+MOVE_NUM:STAT_NUM+2*MOVE_NUM],nums[:,STAT_NUM:STAT_NUM+MOVE_NUM]]
    # Some legal stock openings repeat; the test is an explicit structural
    # perturbation and needs two distinct ordered payloads.
    if np.array_equal(altered,nums):
        altered[0,STAT_NUM]=nums[0,STAT_NUM]+.25
        altered[0,STAT_NUM+MOVE_NUM]=nums[0,STAT_NUM+MOVE_NUM]-.25
    order=codec.add_query(base,enc,"full",base["max"],"ordinary",(tags,altered,roster))
    nums=np.concatenate([nums,nums[:1]])
    tags=np.concatenate([tags,tags[:1]])
    count=codec.add_query(base,enc,"full",base["max"],"ordinary",(tags,nums,roster+.25))
    assert len(registry())==42 and all(query(e)[1].shape[1]==ENEMY_NUM for e in registry())
    return codec,(original,invert,upgraded,repeat,hidden),(balanced,context,low,other,order,count)


def stage(device):
    torch.manual_seed(20201208)
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    codec,build,qs=fixtures()
    model=BV64().to(device)
    batch=codec.arrays(device)
    tensor=lambda row:torch.as_tensor(row,device=device)
    with torch.inference_mode():
        base=model(batch.builds(tensor([build[0]])),batch.queries(tensor([qs[0]])))
        output=model(batch.builds(tensor(list(build))),batch.queries(tensor([qs[0]]*len(build))))
        torch.testing.assert_close(base[0],output[1],atol=3e-6,rtol=3e-6)
        torch.testing.assert_close(base[0],output[4],atol=3e-6,rtol=3e-6)
        distinct={k:float((base[0]-output[i]).abs().max().item()) for i,k in ((2,"upgrade"),(3,"repeat"))}
        packed=batch.queries(tensor(qs))
        grouped=model.multi(batch.builds(tensor([0])),tuple(x[None] for x in packed))[0]
        torch.testing.assert_close(grouped,model(batch.builds(tensor([0]*len(qs))),packed),atol=3e-6,rtol=3e-6)
        torch.testing.assert_close(grouped[0],grouped[1],atol=3e-6,rtol=3e-6)
        for i,label in ((2,"hp"),(3,"encounter"),(4,"move_order"),(5,"enemy_count")):
            distinct[label]=float((grouped[i]-grouped[0]).abs().max().item())
        assert all(v>1e-5 for v in distinct.values()),distinct
        # Identical token multisets with swapped event/effect pairing.
        A=[("exhaust","any","self","draw",2,"after","exact"),("hp_loss","any","self","strength",2,"after","exact")]
        B=[("exhaust","any","self","strength",2,"after","exact"),("hp_loss","any","self","draw",2,"after","exact")]
        vectors=[]
        for pair in (A,B):
            encoded=[resolve_record(x) for x in pair]
            ids,numeric=map(tensor,zip(*encoded,strict=True))
            u=torch.cat((model.record_tokens(ids).flatten(1),numeric.float()),-1)
            vectors.append(model.record(u).sum(0))
        assert (vectors[0]-vectors[1]).abs().max().item()>1e-5
    audit={}
    for group,titles in CHECKED.items():
        for title in titles:
            a=make_records(group,title,{"level":0,"damage":12})
            b=make_records(group,title,{"level":1,"damage":15})
            assert a[1]==b[1]=="audited_component",title
            audit[title]=dict(group=group,base=a[0],upgrade=b[0])
    model.eval()
    def sync():
        if device=="cuda":
            torch.cuda.synchronize()
    def timer(fn,count):
        values=[]
        with torch.inference_mode():
            for _ in range(12):
                fn()
            for _ in range(4):
                sync()
                t=perf_counter()
                for _ in range(count):
                    fn()
                sync()
                values.append((perf_counter()-t)*1000/count)
        return float(np.median(values))
    singles=batch.builds(tensor([0])),batch.queries(tensor([0]))
    thirtytwo=batch.builds(tensor([0,1,2,3]*8)),batch.queries(tensor([1,2,3,4]*8))
    profile=dict(single_ms=timer(lambda:model(*singles),40),
        single_six_shared_ms=timer(lambda:model.multi(singles[0],tuple(x[None] for x in packed)),40),
        batch32_ms=timer(lambda:model(*thirtytwo),30))
    # No checkpoint is selected in this engineering-only dtype/dose check.
    training=None
    if device=="cuda":
        stepper=torch.optim.AdamW(model.parameters(),lr=.00035,weight_decay=.01)
        args=batch.builds(tensor([0,1,2,3]*32)),batch.queries(tensor([1,2,3,4]*32))
        z=tensor([0.,1.,0.,1.]*32)
        h=tensor([64.,40.,64.,40.]*32)
        y=tensor([67.,0.,54.,0.]*32)
        model.train()
        sync()
        begin=perf_counter()
        for i in range(256):
            stepper.zero_grad(set_to_none=True)
            p=model(*args)
            loss,_,_=objective(p,z,h,y)
            loss.backward()
            norm=torch.nn.utils.clip_grad_norm_(model.parameters(),2.,error_if_nonfinite=True)
            stepper.step()
        sync()
        training=dict(updates=256,seconds=perf_counter()-begin,peak_cuda_bytes=torch.cuda.max_memory_allocated(),
                      loss=float(loss),last_preclip_norm=float(norm))
    save(OUT/f"engineering-{device}.json",dict(passed=True,device=device,params=sum(x.numel() for x in model.parameters()),
        checks=dict(output_differences=distinct,records_association=True,metadata_invariance=True,
                    permutation_invariance=True,shared_queries=True,mode_same_hp=True),
        audited=audit,training_smoke=training,timing=profile,enemy_ref=sha(OUT/"enemy-native.json")))
    print("BV64 checks",device,profile,training,flush=True)


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("device",choices=("cpu","cuda"))
    stage(cli.parse_args().device)
