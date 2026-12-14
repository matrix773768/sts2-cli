"""Directly replay residual preferences on the same menu with the marker rotated."""
from night import *
import gzip,orjson,torch
from rl_policy import ActorCritic,BUILD,features
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

def source(ref):
    row,=orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))["worlds"]
    if not row["resolved"]:
        return []
    return [m for m,d in zip(row["menus"],row["decisions"],strict=True)
            if d["reason"]=="greedy" and d["kind"]=="card" and len(d["probs"])==4]


@torch.no_grad()
def probe():
    torch.set_num_threads(1)
    data=HISTORY/"panels/det-A"
    refs=[read(data/f"{seed}.receipt.json")["file"] for seed in read(data/"plan.json")["seeds"][::8]]
    old={r["path"]:r for r in read(TWO/"external-index.json.gz")}
    assert all(old[r["path"]]==r for r in refs)
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows=[features(m) for l in pool.map(source,refs) for m in l]
    s=torch.stack([v[0] for v in rows])
    o=torch.stack([v[1] for v in rows])
    b=torch.tensor([v[2] for v in rows])
    idx=torch.arange(len(b))
    output={}
    for tag in ("B1","B2","B3","M1","M2","M3"):
        src=JOB if tag.startswith("M") else HISTORY
        params=read(src/f"models/{tag}.json")
        net=ActorCritic().eval()
        net.load_state_dict(torch.load(open_pin(params["checkpoint"]),weights_only=False,map_location="cpu")["model"])
        test={}
        for j in range(4):
            opts=o.clone()
            opts[:,:,BUILD]=0
            marked=(b+j)%4
            if tag.startswith("B"):
                opts[idx,marked,BUILD]=1
            z=net(s,opts,torch.full((len(idx),4),.25))[0]
            gap=z[idx,marked]-z.scatter(1,marked[:,None],-torch.inf).max(1).values
            test[str(j)]=dict(strict=int((gap>1e-5).sum()),margin=float(gap.median()),
                              first=int((z.argmax(1)==marked).sum()))
            if j==0:
                reference=z
            if tag.startswith("M"):
                assert torch.equal(z,reference)
        output[tag]=test
        print(tag,test["0"],sum(test[str(j)]["strict"] for j in (1,2,3)),flush=True)
    result=dict(ancestors=len(refs),n=len(rows),hits=output)
    assert result["n"]==1284 and output["B3"]["0"]["strict"]==1284
    if (JOB/"probe.json").exists():
        assert read(JOB/"probe.json")==result
    else:
        active()
        save(JOB/"probe.json",result)

if __name__=="__main__":
    probe()
