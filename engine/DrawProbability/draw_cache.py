"""Re-encode only draw inputs from SEARCH-2's archived public candidate boards."""
from collections import Counter
from time import perf_counter

import torch

from draw_paths import BASE, HERE, OUT, RAW, SCHEMA, open_pin, pin, read, save, sha
from draw_model import META, META_EXTRA, fill_public
from general_cache import load
from general_model import DRAW_ZONES, bucket_size


def build():
    torch.set_num_threads(1)
    start=perf_counter()
    source=read(BASE/"features-main.json")
    cache=torch.load(open_pin(source["binary"]),map_location="cpu",weights_only=False)
    base_proof={k:cache[k] for k in ("frozen","production","old_receipt")}
    old=cache["weights"]
    w=old.new_zeros((*old.shape[:-1],4))
    w[...,:3]=old
    m=cache["meta"].new_zeros((len(old),META+META_EXTRA))
    m[...,:META]=cache["meta"]
    by_id={x["id"]:x for x in source["roots"]}
    coverage={}
    bound=set()
    for split,records in cache["records"].items():
        counts=Counter()
        causes=Counter()
        for row in records:
            entry=by_id[row["root"]["id"]]
            assert split==entry["split"]
            if entry["recipe"] is not None:
                routes=load(entry["recipe"])["routes"]
            else:
                battle=load(entry["source"])
                routes=next(q["routes"] for q in battle["roots"] if q["root"]["id"]==entry["id"])
            paths={p["id"]:p for p in routes}
            for name,i in row["actions"].items():
                assert i not in bound
                bound.add(i)
                route=paths[name]
                ctx=route["context"]
                action=next(a for a in ctx["actions"] if a["native"]==route["action"])
                board=ctx["board"]
                count=len(board["hand"])+sum(bucket_size(board,z) for z in DRAW_ZONES)
                assert count<=w.shape[1] and not old[i,count:].any()
                law=fill_public(w[i,:count],m[i],board,action)
                row["detail"][name]["probability"]=law
                counts["all"]+=1
                counts["old_exact_positive"]+=int(old[i,:,1].sum()>0)
                counts["explicit_draw"]+=int((law["request"] or 0)>0)
                counts["base_positive"]+=law["base_positive"]
                counts["exact_positive"]+=law["exact_positive"]
                counts["base_explicit"]+=law["base_positive"] and (law["request"] or 0)>0
                counts["exact_explicit"]+=law["exact_positive"] and (law["request"] or 0)>0
                counts["status/"+law["status"]]+=1
                counts["complex"]+=bool(law["reasons"])
                if (law["request"] or 0)>0:causes.update(law["reasons"])
        coverage[split]=dict(counts=counts,explicit_flags=causes,roots=len(records))
    assert bound==set(range(len(w)))
    assert tuple(coverage[k]["counts"]["old_exact_positive"] for k in ("train","dev"))==(38,0)
    for v in coverage.values():
        c=v["counts"]
        assert c["base_explicit"] >= .8*c["explicit_draw"], c
    cache.update(weights=w,meta=m)
    schema=dict(model=sha(HERE/"draw_model.py"),cache=sha(HERE/"draw_cache.py"))
    dest=RAW/"probability-features.pt"
    tmp=dest.with_suffix(".writing")
    torch.save(dict(format=SCHEMA,schema=schema,source=source["binary"],cache=cache),tmp)
    tmp.replace(dest)
    save(OUT/"coverage.json",dict(coverage=coverage,feature=pin(dest),source=source["binary"],
             immutable=base_proof,schema=schema,seconds=perf_counter()-start))
    print(coverage,flush=True)


if __name__=="__main__":build()
