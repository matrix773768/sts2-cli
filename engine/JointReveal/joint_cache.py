"""Rebuild only parameter-independent indices for the C/R training corpus."""
from time import perf_counter

import torch

from joint_paths import HERE,OUT,RAW,SCHEMA,SEARCH2,open_pin,pin,read,save,sha
from draw_fit import state
from general_cache import load
from joint_rows import PublicRows


def scopes(a):
    if a["recipe"] is not None:
        recipe=load(a["recipe"])
        return recipe.get("deck",recipe.get("entry",{}).get("deck")),recipe["routes"]
    bundle=load(a["source"])
    r=next(z for z in bundle["roots"] if z["root"]["id"]==a["id"])
    return r["deck"],r["routes"]


def build():
    torch.set_num_threads(1)
    clock=perf_counter()
    data=read(OUT/"data-audit.json")
    source=state(data["probability_features"])["cache"]
    proof=read(open_pin(data["chosen"]))
    deterministic={a["root"]:a for a in proof["deterministic"]}
    by_id={a["id"]:a for a in proof["roots"]}
    raw_actions=[None]*len(source["mapstate"])
    reader=PublicRows()
    for records in source["records"].values():
        for root in records:
            rid=root["root"]["id"]
            deck,routes=scopes(by_id[rid])
            assert deck
            by_name={x["id"]:x for x in routes}
            for name,i in root["actions"].items():
                route=by_name[name]
                assert raw_actions[i] is None
                assert route["context"]["board"]["hp"]==root["detail"][name]["source_hp"]
                raw_actions[i]=(route["context"],deck,route["action"])
            mapping={}
            if root["det"]:
                q=deterministic[rid]
                assert q["deck"]==deck
                for r in q["candidates"]:
                    b=r["board"]
                    mapping[r["id"]]=dict(index=reader.add_c(b,deck),hp=b["hp"],
                                           terminal=b.get("terminal",False))
            assert set(mapping)==set(root["det"])
            root["c_actions"]=mapping
    assert all(x is not None for x in raw_actions)
    for i,(c,deck,action) in enumerate(raw_actions):
        assert reader.add_r(c,deck,action)==i
    natural=[]
    for a in proof["natural"]:
        original=a["root"]
        ids={}
        values={}
        for step,board in a["board"]:
            assert not board.get("terminal")
            key=f"C{step}"
            ids[key]=dict(index=reader.add_c(board,a["deck"]),hp=board["hp"],terminal=False)
            values[key]=[[a["ending"][field]] for field in ("hp","win","potions")]
        assert len(ids)==len(a["board"])
        root=dict(original,id=original["id"]+"/natural-C")
        natural.append(dict(root=root,split="train",kind="natural_C",actions={},detail={},det={},
                            c_actions=ids,folds=dict(primary=values),top=None))
    packed=reader.pack(source["weights"],source["meta"])
    assert packed["resources"].shape[1]==packed["weights"].shape[1]
    counts={k:list(v.shape) for k,v in packed.items() if isinstance(v,torch.Tensor)}
    proof_ids={s:sha(HERE/s) for s in ("joint_audit.py","joint_cache.py","joint_rows.py")}
    file=RAW/"raw-features.pt"
    tmp=file.with_suffix(".writing")
    torch.save(dict(schema=SCHEMA,format=proof_ids,tensors=packed,records=source["records"],natural=natural,
                    data=sha(OUT/"data-audit.json")),tmp)
    tmp.replace(file)
    save(OUT/"feature-index.json",dict(raw=pin(file),format=proof_ids,counts=counts,
             enemy_groups=packed["groups"],natural_fights=len(natural),seconds=perf_counter()-clock))
    print("packed",counts,"natural fights",len(natural),flush=True)


def read_cache():
    ledger=read(OUT/"feature-index.json")
    frozen=state(ledger["raw"])
    assert frozen["schema"]==SCHEMA
    assert frozen["format"]==ledger["format"] and frozen["data"]==sha(OUT/"data-audit.json")
    return frozen,ledger


if __name__=="__main__":build()
