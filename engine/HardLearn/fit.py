"""Original-network supervised training on world-disjoint verified C records."""
import argparse
from collections import Counter
from functools import lru_cache
import os
import time

import numpy as np
import torch

from design import LR,RNG,TOTAL,protocol
from learn_paths import HARD,HIST,MARKS,MODELS,OUT,PINS,ROOMS,TRAIN,bind,clock,deadline,delta,pinned,read,save,sha

def fast_read(path):
    import gzip
    import orjson
    data=path.read_bytes()
    return orjson.loads(gzip.decompress(data) if path.suffix==".gz" else data)


def write_tensor(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".partial")
    torch.save(value,tmp)
    os.replace(tmp,path)


def build(arm):
    from pipeline import p
    import gzip
    import orjson

    train=OUT/"train-O96.json"
    inventory=HARD/"inventory.json"
    old_teacher="A32" if arm=="A" else "O96"
    old_receipts=[HARD/f"{stage}-{old_teacher}.json" for stage in ("battle","natural")]
    input_files=[inventory if arm=="A" else train,*old_receipts,OUT/"protocol.json"]
    stamps={str(f.relative_to(HARD.parents[1])):sha(f) for f in input_files}
    encoded=MODELS/f"J-{arm}-encoded.pt"
    if encoded.exists():
        arrays=torch.load(encoded,weights_only=False,map_location="cpu",mmap=True)
        assert arrays["stamps"]==stamps
        return arrays
    rows=p.exact_score.PublicRows()
    # Keep encoded identity as the original full public card facts.
    @lru_cache(maxsize=16000)
    def deck_key(payload):
        return [rows.card(c) for c in orjson.loads(payload)]

    def make():
        return dict(rows=[],target=[],groups=[],source=[],stratum=[])

    def add(store,board,deck,target,world,room,compact_cards=None):
        assert not board.get("terminal") and not any(k in board for k in ("rng","physical","hidden_draw","draw_order"))
        if compact_cards is None:
            encoded_deck=orjson.dumps(deck)
            row=rows.encode(board,deck_key(encoded_deck),encoded_deck)
        else:
            row=rows.board(board,deck,compact_cards)
        store["rows"].append(row)
        store["target"].append(target)
        store["groups"].append(1+len(board["enemies"]))
        store["source"].append(world)
        store["stratum"].append(room if room in ROOMS else "Ordinary")

    stores={k:make() for k in ("train","Hard","Natural")}
    eligible=set()
    pending=[]
    if arm=="A":
        catalog=fast_read(inventory)
        first,count=fast_read(HIST/"protocol.json")["splits"]["v_train"]
        indices={r:fast_read(pinned(catalog["rooms"][r]["index"])) for r in ROOMS}
        ptr={}
        wanted={}
        for r,data in indices.items():
            assert len(data["rows"])==catalog["rooms"][r]["fights"]
            for row in data["rows"]:
                pin=data["sources"][row["source"]]
                path=pin["path"]
                ptr[path]=pin
                wanted.setdefault(path,[]).append((r,row))
        for i,(path,position) in enumerate(wanted.items()):
            worlds=fast_read(pinned(ptr[path]))
            compact_cards={}
            for room,r in position:
                world=worlds[r["world_index"]]
                assert world["world"]==r["world"]
                assert first<=r["world"]<first+count
                eligible.add(r["world"])
                fight=world["settled"][r["fight_index"]]
                assert (room,fight["enc"],fight["entry_step"],fight["hp"])==(fight["room"],r["enc"],r["entry_step"],r["hp"])
                if r["world_index"] not in compact_cards:
                    compact_cards[r["world_index"]]=p.wire.panel.card_table(world["cards"])
                for _,c in fight["cs"]:
                    add(stores["train"],c,fight["deck"],c["hp"]-fight["hp"],r["world"],room,
                        compact_cards[r["world_index"]])
            if i%256==0:
                print("JA encoded shards",i,len(stores["train"]["rows"]),flush=True)
        assert Counter(stores["train"]["stratum"])=={"Elite":35582,"Boss":55052}
    else:
        data=fast_read(train)
        assert data["teacher_budget"]=="O96" and data["complete"]
        for i,pin in enumerate(data["files"]):
            batch=fast_read(pinned(pin))
            if i%128==0:
                print("JB encoded shards",i,len(stores["train"]["rows"]),flush=True)
            for r in batch["records"]:
                eligible.add(r["seed"])
                room=r["room"]
                assert TRAIN[0]<=r["seed"]<sum(TRAIN) and room in ROOMS
                if not r["verified"]:
                    pending.append((r["seed"],r["offset"],r["status"]))
                    continue
                for _,c in r["C"]:
                    add(stores["train"],c,r["deck"],c["hp"]-r["hp"],r["seed"],room)
    for kind,path in zip(("Hard","Natural"),old_receipts,strict=True):
        data=fast_read(path)
        panel=fast_read(HARD/("panel.json" if kind=="Hard" else "natural-panel.json"))
        assert data["panel"]==sha(HARD/("panel.json" if kind=="Hard" else "natural-panel.json"))
        entries={(r["job"]["seed"],len(r["job"]["prefix"])):r["deck"]
                 for rr in panel["panels"].values() for r in rr}
        assert eligible.isdisjoint(k[0] for k in entries)
        for pin in data["files"]:
            for r in fast_read(pinned(pin))["records"]:
                assert r["verified"]
                deck=entries[r["seed"],r["offset"]]
                for _,c in r["C"]:
                    add(stores[kind],c,deck,c["hp"]-r["hp"],r["seed"],r["room"])

    def tensorize(s):
        arr=np.zeros((len(s["rows"]),max(map(len,s["rows"]))),dtype=np.int32)
        for i,x in enumerate(s["rows"]):
            arr[i,:len(x)]=x
        return dict(arr=torch.from_numpy(arr),target=torch.tensor(s["target"],dtype=torch.float32),
                    groups=max(s["groups"]),strata=np.asarray(s["stratum"]),worlds=len(set(s["source"])))
    data={k:tensorize(v) for k,v in stores.items()}
    table=torch.tensor(rows.table,dtype=torch.float32)
    out=dict(data,table=table,stamps=stamps,excluded_pending=pending,teacher=old_teacher)
    write_tensor(encoded,out)
    print("Encoded",arm,[(k,len(s["target"])) for k,s in data.items()],"table",len(table),flush=True)
    return out


@torch.inference_mode()
def predict(model,table,sets):
    scores={}
    for name,panel in sets.items():
        pred=torch.cat([model(table,indices,panel["groups"]) for indices in panel["arr"].split(384)])
        errors=(panel["target"]-pred).numpy()
        strat={}
        for s in sorted(set(panel["strata"])):
            e=errors[panel["strata"]==s]
            strat[s]=dict(n=len(e),mae=float(np.abs(e).mean()),rmse=float(np.square(e).mean()**.5),bias=float(e.mean()))
        scores[name]=strat
    return scores


def fit(arm,stop,threads):
    from pipeline import p

    designed=protocol()
    begin=clock()
    torch.set_num_threads(threads)
    pack=build(arm)
    table=pack["table"]
    train=pack["train"]
    sets={k:pack[k] for k in ("Hard","Natural")}
    path=OUT/f"J-{arm}-curve.json"
    model=p.wire.Score().model
    assert sum(x.numel() for x in model.parameters())==154673
    model.load_state_dict(torch.load(pinned(PINS["value"]),map_location="cpu",weights_only=False)["model"])
    opt=torch.optim.AdamW(model.parameters(),lr=LR,weight_decay=.01)
    gen=np.random.default_rng(RNG)
    indices={r:np.flatnonzero(train["strata"]==r) for r in ROOMS}
    seen=np.zeros(len(train["target"]),dtype=np.bool_)
    position=0
    curve=[]
    cost=Counter()
    identity=dict(protocol=designed,teacher=pack["teacher"],encoded=pack["stamps"])
    if path.exists():
        saved=read(path)
        assert saved["identity"]==identity
        curve=saved["checkpoints"]
        pos=curve[-1]
        state=torch.load(pinned(pos["checkpoint"]),map_location="cpu",weights_only=False)
        assert state["identity"]==identity and state["step"]==pos["step"]
        position=state["step"]
        model.load_state_dict(state["model"])
        opt.load_state_dict(state["optimizer"])
        gen.bit_generator.state=state["sampler"]
        torch.set_rng_state(state["torch_rng"])
        seen=state["seen"]
        cost.update(saved["cost"])

    def record(step,train_squares):
        elapsed=delta(begin,clock())
        model.eval()
        pred=predict(model,table,sets)
        model.train()
        point=MODELS/f"J-{arm}-step-{step:05d}.pt"
        if point.exists():
            raise FileExistsError(point)
        item=dict(step=step,dev=pred,coverage={r:dict(unique=int(seen[idx].sum()),available=len(idx),
           presentations=step*80) for r,idx in indices.items()},train_rmse={k:float(np.mean(v)**.5) if v else None
           for k,v in train_squares.items()},timing=elapsed)
        write_tensor(point,dict(model=model.state_dict(),optimizer=opt.state_dict(),sampler=gen.bit_generator.state,
              identity=identity,step=step,seen=seen,curve=curve,metrics=item,torch_rng=torch.get_rng_state()))
        curve.append(dict(item,checkpoint=bind(point)))
        save(path,dict(identity=identity,checkpoints=curve,teacher=pack["teacher"],training_worlds=train["worlds"],
                       C=len(train["target"]),excluded_pending=pack["excluded_pending"],
                       cost=dict(cost+Counter(elapsed)),requested=stop,threads=threads))
        print("J-"+arm,step,[(r,round(x["rmse"],4)) for r,x in pred["Hard"].items()],flush=True)

    started=deadline("LEARN_RESEARCH_END")
    mse={r:[] for r in ROOMS}
    if not curve:
        record(0,mse)
    for step in range(position+1,stop+1):
        ns=[gen.choice(indices[r],80,replace=True) for r in ROOMS]
        index=np.concatenate(ns)
        seen[index]=True
        residual=model(table,train["arr"][index],train["groups"])-train["target"][index]
        sq=residual.square()
        loss=sq.mean()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),10.)
        opt.step()
        for r,x in zip(ROOMS,sq.detach().split(80),strict=True):
            mse[r].append(float(x.mean()))
        if step in MARKS:
            record(step,mse)
            mse={r:[] for r in ROOMS}
            if time.time()+60>=started:
                break


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("arm",choices=("A","B"))
    parser.add_argument("--steps",type=int,choices=MARKS,default=TOTAL)
    parser.add_argument("--threads",type=int,default=4)
    a=parser.parse_args()
    fit(a.arm,a.steps,a.threads)
