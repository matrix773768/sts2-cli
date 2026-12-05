"""Check that the merged N4 feature bank reproduces raw public Ordinary states."""
from time import sleep,time

import numpy as np
import torch

from night_paths import OUT, arm_directory, cutoff, read, seal, sha
from mixed_value import merge, ordinary_rows
from encode_corpus import Cache
from public_v2 import PublicEncoder


def run():
    torch.set_num_threads(1)
    out=arm_directory("N4")
    index=out/"ordinary-cache.json"
    while not index.exists():
        if time()+120>=cutoff("value_safe"):
            return
        sleep(7)
    ordinary=read(OUT/"value/ordinary/index.json")
    archive=read(index)
    assert archive["source"]==sha(OUT/"value/ordinary/index.json")
    cache=Cache()
    ids=merge(cache,archive["files"])
    random=np.random.default_rng(1262026)
    targets=sorted(random.choice(len(ids),96,replace=False).tolist())
    selected=[]
    stream=(row for ref in ordinary["files"] for row in ordinary_rows(ref))
    t=iter(targets)
    next_index=next(t)
    for i,x in enumerate(stream):
        if i==next_index:
            selected.append(x)
            next_index=next(t,None)
            if next_index is None:break
    assert len(selected)==len(targets)
    board,deck,labels,meta=zip(*selected,strict=True)
    actual,y=cache.batch(ids[targets])
    public=PublicEncoder().prepare_pairs(board,deck).batch
    u=actual.indices!=0
    assert torch.equal(u,public.indices!=0)
    assert torch.equal(actual.table[actual.indices.long()][u],public.table[public.indices.long()][u])
    for field in ("rows","weights","windows","moves","alive","conditions"):
        assert torch.equal(getattr(actual,field),getattr(public,field)),field
    torch.testing.assert_close(y,torch.as_tensor(labels,dtype=torch.float32),rtol=0,atol=0)
    assert np.array_equal(cache.meta[ids[targets]],np.asarray(meta))
    seal(out/"ordinary-acceptance.json",dict(count=len(selected),worlds=len({m[2] for m in meta}),
                     complete_ordinary_C=len(ids),pointwise_ragged_parity="FP32 bit-identical",
                     archive=sha(index)))
    print("N4 ordinary cache equals direct live encoding on",len(selected),"fixed C",flush=True)


if __name__=="__main__":
    run()
