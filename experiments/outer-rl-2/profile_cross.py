"""Balanced external test of the sealed profile models with disjoint ancestors."""
from rl2_env import JOB,pin,open_pin,read,save,active
from profile_long import Profile,previous,Codec,BuildBatch,torch
from profile_long_data import HIVE,Proof,configure
from profile_metrics import refs,interval,order
from rl2_stage import OUT,stage,event,launch,tp8_run
from collections import defaultdict,Counter
from hashlib import sha256
from itertools import combinations
import numpy as np
import orjson
import gzip
import sys

P=JOB/"profile"
PATH=OUT/"cross-native.json.gz"
MODELS=["Enemy","Stage","ADD","ABS","DIFF","RANK"]


def select():
    active()
    # Take distinct ancestors in ascending roster order. Act 2 has priority while filling.
    quota={"HIVE":32,"Overgrowth":16,"Underdocks":16}
    folder=JOB/"panels/rep0-legacy"
    roster=read(folder/"plan.json")["seeds"]
    used={r["menu"]["seed"] for rows in read(P/"cells.json.gz").values() for r in rows}
    assert not used&set(roster)
    configure(OUT/"inspect-cross")
    lab=Proof(open_pin(HIVE),False)
    chosen=[]
    cases=[]
    try:
        for j,seed in enumerate(roster):
            ref=read(folder/f"{seed}.receipt.json")["file"]
            w=orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))["worlds"][0]
            states=stage(lab,seed,w)
            for act in [2,1]:
                if act not in states:
                    continue
                item=states[act]
                source,pool,tape=(item[k] for k in ("src","pool","tape"))
                region=source["region"]
                if quota[region]<=0:
                    continue
                quota[region]-=1
                normals=sorted(pool["normal"],key=lambda e:sha256(("profile0/cross/"+e).encode()).digest())[:4]
                enemies=normals+sorted(pool["elite"])+[pool["boss"]]
                assert len(enemies)==len(set(enemies))==8
                chosen.append(dict(source=source,enemies=enemies,seed=seed,reference=ref))
                for pos,enemy in enumerate(enemies):
                    tier="N" if pos<4 else "E" if pos<7 else "Boss"
                    for k in range(20):
                        key=event(seed,act,enemy,k,"profile-cross")
                        cases.append(dict(id=len(cases),tier=tier,act=act,menu=dict(seed=seed,tape=tape[:-1]),
                            option=tape[-1],source=source,scenario=dict(encounter=enemy,mode="full",key=key)))
                break
            if not sum(quota.values()):
                break
    finally:
        lab.close()
    assert len(cases)==10240==len({r["scenario"]["key"] for r in cases})
    template=read(OUT/"sample-native.json.gz")
    plan=dict(cases=cases,chosen=chosen,examined=j+1,fit=pin(P/"fit.json"),
              **{k:template[k] for k in ("policy","binary","proof")})
    save(PATH,plan)
    predict(read(PATH))


def predict(plan):
    torch.set_num_threads(1)
    codec=Codec()
    sources=[r["source"] for r in plan["chosen"]]
    for s in sources:
        codec.add_build(s)
    batch=BuildBatch(tuple(torch.from_numpy(x) for x in codec.build_arrays()))
    x=batch.builds(torch.arange(len(sources)))
    pub=torch.tensor([previous.context(s,s["max"]) for s in sources])
    tier=torch.tensor([[0]*4+[1]*3+[2]]*len(sources))
    prior=refs(read(P/"cells.json.gz")["train"])
    preds=dict(Enemy=[[prior[e] for e in r["enemies"]] for r in plan["chosen"]],
               Stage=[[prior.get((e,r["source"]["act"],"middle"),prior[e]) for e in r["enemies"]] for r in plan["chosen"]])
    for name in MODELS[2:]:
        source=read(open_pin(plan["fit"]))["arms"][name]["model"]
        blob=torch.load(open_pin(source),map_location="cpu",weights_only=True)
        vocab=blob["vocab"]
        net=Profile(len(vocab),name=="ADD").eval()
        net.load_state_dict(blob["weights"])
        enemies=torch.tensor([[vocab.index(e) for e in r["enemies"]] for r in plan["chosen"]])
        with torch.no_grad():
            preds[name]=net(x,pub,enemies,tier).numpy().tolist()
    save(P/"cross-plan.json",dict(panel=pin(PATH),predictions=preds,models=MODELS,
        split="0:10 / 10:20, per enemy",fields=["mae","pair_mae","order","within","top3","residual_order"]))


def measure():
    from tp8_validate import validate_policy
    saved=read(P/"cross-plan.json")
    plan=read(open_pin(saved["panel"]))
    folder=JOB/"queries/stage-cross-native"
    raw=np.full(10240,np.nan)
    dead=0
    for f in folder.glob("lane-*.jsonl"):
        for line in f.read_bytes().splitlines():
            log=orjson.loads(line)
            body=orjson.loads(gzip.decompress(open_pin(log["file"]).read_bytes()))
            i=log["id"]
            case=plan["cases"][i]
            proof=body["proof"]
            assert proof["verified"] and not proof["invalid"] and np.isnan(raw[i])
            assert case["scenario"]["key"]==proof["query"]["key"] and case["menu"]["seed"]==proof["seed"]
            assert case["source"]["max"]==proof["entry"]["entry_hp"] and case["scenario"]["encounter"]==proof["query"]["enc"]
            validate_policy(case,body,"o96")
            dead+=int(not proof["win"])
            raw[i]=case["source"]["max"]-(proof["hp"] if proof["win"] else 0)
    assert np.isfinite(raw).all()
    y=raw.reshape(-1,8,2,10).mean(-1)
    folds=y.transpose(2,0,1)
    observed=y.mean(2)
    a,b=np.triu_indices(8,1)
    within=((a<4)==(b<4))&(b!=7)
    diff=lambda x:x[:,a]-x[:,b]
    gap=diff(observed)
    ref=diff(np.array(saved["predictions"]["Stage"]))
    def avg(values,use):
        return (values*use).sum(1)/use.sum(1).clip(1)
    def ordering(x,z,mask=True):
        return avg(order(x,z),(x!=0)&mask)
    x,z=map(diff,folds)
    reliability=interval(np.column_stack((ordering(x,z,z!=0),ordering(x,z,within&(z!=0)),
                                          order(x-ref,z-ref).mean(1),abs(folds[0]-folds[1]).mean(1))))
    result={}
    for name,v in saved["predictions"].items():
        p=np.array(v)
        d=diff(p)
        top=np.take_along_axis(observed,p.argsort(1)[:,-3:],axis=1)
        result[name]=np.column_stack((abs(p-observed).mean(1),abs(d-gap).mean(1),ordering(gap,d),
            ordering(gap,d,within),(top>=np.sort(observed,axis=1)[:,[-3]]).mean(1),ordering(gap-ref,d-ref)))
    save(P/"cross-loss.json.gz",dict(loss=raw.tolist()))
    estimate={k:interval(v) for k,v in result.items()}
    save(P/"cross.json",dict(plan=pin(P/"cross-plan.json"),loss=pin(P/"cross-loss.json.gz"),examined=plan["examined"],
         deaths=dead,fields=saved["fields"],fold=reliability,estimates=estimate,
         by_act={k:[v[[row["source"]["act"]==act for row in plan["chosen"]]].mean(0).tolist() for act in (1,2)] for k,v in result.items()},
         vs_abs={k:interval(v-result["ABS"]) for k,v in result.items()}))
    print({k:v["mean"] for k,v in estimate.items()})


if __name__=="__main__":
    if sys.argv[1]=="plan":
        select()
    else:
        if sys.argv[1]=="run":
            try:
                launch("cross")
            except SystemExit as e:
                if e.code:
                    raise
        measure()
