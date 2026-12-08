"""Bit-preserving C-only input banks for TEMP-2B, frozen N4 and new Hard."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from types import SimpleNamespace
from time import perf_counter

import numpy as np
import torch

from e_paths import FIRST,FRESH,MODE,NIGHT,NIGHT_RAW,OUT,RAW,read,receipt,save,seal,sha,verify_asset
from corpus_io import DEPLOYED,G,N,NATURAL,branch_shard
from data import open_corpus,pack
from encode_corpus import Bank
from public_v2 import PublicEncoder

KEYS=("card","entity","ptr","meta","target")
SHARDS=24


def ordinary_pins():
    index=NIGHT/"ordinary/index.json"
    contract=NIGHT/"ordinary/contract.json"
    cache=NIGHT/"N4/ordinary-cache.json"
    spec=read(contract)
    ordinary=read(index)
    features=read(cache)
    assert ordinary["reached"] and ordinary["counts"]["C"]==44866 and ordinary["counts"]["verified"]==16384
    assert spec["budget"]==96 and ordinary["contract"]==sha(contract) and features["source"]==sha(index)
    for ref in ordinary["files"]:
        assert sha(NIGHT_RAW/ref["path"])==ref["sha256"]
    rows=[]
    for pin in features["files"]:
        path=NIGHT_RAW/pin["file"]
        assert sha(path)==pin["sha256"]
        rows.append(receipt(path))
    return dict(index=sha(index),contract=sha(contract),raw_shards=len(ordinary["files"]),fights=16384,
                C=44866,worlds=ordinary["worlds"],files=rows)


def thin_encode(spec):
    idx,refs,identity,policy=spec
    path=RAW/"features"/policy[:16]/f"hard-{idx:04}.npz" if len(policy)==64 else RAW/"features"/f"hard-{idx:04}.npz"
    note=path.with_suffix(".json")
    if path.is_file() and note.is_file():
        saved=read(note)
        assert saved["identity"]==policy and verify_asset(saved["pin"])==path
        return saved
    torch.set_num_threads(1)
    encoder=PublicEncoder()
    card=Bank((16,))
    entity,ptr,labels,meta=[],[],[],[]
    source=(item for r in refs for item in branch_shard(r,identity))
    last=None
    mapper=[]
    size=0
    checks=0
    watched=[]
    while items:=list(islice(source,160)):
        boards,decks,y,m=zip(*items,strict=True)
        proto=encoder.prepare_pairs(boards,decks,side=False).batch
        table,ids=proto.table.numpy(),proto.indices.numpy()
        if encoder.rows is not last:
            last=encoder.rows
            mapper=[]
        mapper.extend(card.insert(x) for x in table[len(mapper):])
        remap=np.asarray(mapper,np.int32)
        for i,b in enumerate(boards):
            count=int(np.count_nonzero(ids[i]))
            assert ids[i,:count].all() and not ids[i,count:].any()
            refs=remap[ids[i,:count]]
            if checks<24:
                expected=PublicEncoder().prepare_pairs([b],[decks[i]]).batch
                baseline=expected.table[expected.indices.long()][0].numpy()
                np.testing.assert_array_equal(np.asarray([card.rows[j] for j in refs]),baseline)
                assert y[i]==b["hp"]-m[i][8]
                assert expected.groups==len(b["enemies"])+1
                checks+=1
                watched.append((m[i][2],m[i][3],m[i][4],m[i][5]))
            ptr.append((size,0,0,count,0,len(b["enemies"])))
            entity.append(refs)
            size+=count
        meta.extend(m)
        labels.extend(y)
    if not ptr:
        return None
    assert checks>=min(24,len(ptr))
    arrays=dict(card=card.array(),entity=np.concatenate(entity),ptr=np.asarray(ptr,np.int32),
                meta=np.asarray(meta,np.int64),target=np.asarray(labels,np.float32))
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".partial")
    with tmp.open("wb") as stream:
        np.savez(stream,**arrays)
    tmp.replace(path)
    info=dict(pin=receipt(path),identity=policy,rows=len(ptr),checked=checks,watched=watched)
    save(note,info)
    return info


def bind_source(info):
    source_sha=sha(OUT/"sources-freeze.json")
    assert source_sha==info["source_policy"]
    if info["identity"]==source_sha:
        return source_sha
    # The initial factorial Job omitted the digest in the raw receipt headers.
    # Bind those immutable receipts to the frozen source and their exact waves.
    assert MODE=="factorial" and info["identity"] is None
    progress_path=OUT/"hard-progress.json"
    progress=read(progress_path)
    assert progress["identity"] is None
    refs=[ref for wave in progress["waves"] for ref in wave["shards"]]
    assert [(p["path"],p["sha256"]) for p in refs]==[(p["path"],p["sha256"]) for p in info["shards"]]
    start,limit=FRESH
    cases=0
    for wave in progress["waves"]:
        first=start+256*wave["ordinal"]
        assert first+256<=start+limit and wave["source_worlds"]==256
        for ref in wave["shards"]:
            shard=read(verify_asset(ref))
            assert shard["identity"] is None and shard["origin"]=="CAPACITY-1E/new"
            assert all(first<=seed<first+256 and room in ("Elite","Boss") for seed,_,room in shard["natural_keys"])
            assert shard["stats"]["branch"]==3*shard["stats"]["complete"]
            cases+=len(shard["natural_keys"])
    return seal(OUT/"source-binding.json",dict(source=source_sha,progress=sha(progress_path),
                 index=sha(OUT/"new-hard-index.json"),verified_commits=len(refs),source_battles=cases,
                 method="source-band and immutable shard identity join for the first Job's null embedded digest"))


def run(workers):
    start=perf_counter()
    info=read(OUT/"new-hard-index.json")
    binding=bind_source(info)
    history=ordinary_pins()
    seal(OUT/"ordinary-freeze.json",history)
    contract=dict(raw=sha(OUT/"new-hard-index.json"),ordinary=sha(OUT/"ordinary-freeze.json"),
                  binding=binding,subset=list(KEYS),schema="public C only; no time features",dedup="TEMP-2B alias rule")
    stamp=seal(OUT/"features-contract.json",contract)
    refs=info["shards"]
    queue=[(i//SHARDS,refs[i:i+SHARDS],info["identity"],stamp) for i in range(0,len(refs),SHARDS)]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows=[r for r in pool.map(thin_encode,queue) if r is not None]
    assert rows
    output=dict(identity=stamp,rows=sum(r["rows"] for r in rows),exact_samples=sum(r["checked"] for r in rows),
                files=rows,wall_s=perf_counter()-start)
    save(OUT/"new-cache-index.json",output)
    a,b,info=open_caches()
    prior=read(FIRST/"new-hard-index.json")["balanced"] if MODE=="large" else 0
    assert sum(len(x) for (room,tag),x in b.pools.items() if tag=="G")==65345+2*(prior+read(OUT/"new-hard-index.json")["balanced"])
    save(OUT/"dataset.json",info)
    print("CAPACITY-1E source pools",info,flush=True)


def read_thin(pin):
    with np.load(verify_asset(pin),allow_pickle=False) as f:
        return {k:f[k] for k in KEYS}


def merge(arrays, extra):
    offsets={k:sum(map(len,v)) for k,v in arrays.items()}
    for a in extra:
        a["entity"]+=offsets["card"]
        a["ptr"][:,0]+=offsets["entity"]
        for k in KEYS:
            arrays[k].append(a[k])
            offsets[k]+=len(a[k])


def new_pools(m,begin,old):
    local=m[begin:]
    groups=local[local[:,5]==DEPLOYED,2:5]
    aliases={tuple(r) for r in groups.tolist()}
    assert len(groups)==len(aliases)
    natural=np.flatnonzero(local[:,5]==NATURAL)
    skip={i for i,r in zip(natural,local[natural,2:5].tolist(),strict=True) if tuple(r) in aliases}
    assert len(skip)==len(aliases)
    keep=(local[:,1]==N)
    keep[list(skip)]=False
    pools={}
    for room in (0,1):
        positions=np.flatnonzero((local[:,0]==room)&(local[:,5]==DEPLOYED))
        assert np.all(local[positions[:,None]+np.arange(4),1]==G)
        assert np.all(local[positions[:,None]+np.arange(4),2]==local[positions,2][:,None])
        pools[room,"G"]=np.r_[old[room,"G"],positions+begin]
        pools[room,"N"]=np.r_[old[room,"N"],np.flatnonzero((local[:,0]==room)&keep)+begin]
    return pools


def open_caches():
    started=perf_counter()
    base,details=open_corpus()
    columns={k:[base.arr[k]] for k in KEYS}
    old_pools=base.pools
    old_identity=base.identity
    base_end=len(base.meta)
    del base
    ordinary=read(OUT/"ordinary-freeze.json")
    merge(columns,(read_thin(ref) for ref in ordinary["files"]))
    ordinary_end=sum(len(v) for v in columns["meta"])
    new=read(OUT/"new-cache-index.json")
    assert new["identity"]==sha(OUT/"features-contract.json")
    prior_index=""
    split=None
    if MODE=="large":
        prior=read(FIRST/"new-cache-index.json")
        prior_index=sha(FIRST/"new-cache-index.json")
        assert prior["identity"]==sha(FIRST/"features-contract.json")
        merge(columns,(read_thin(each["pin"]) for each in prior["files"]))
        split=sum(len(a) for a in columns["meta"])
    merge(columns,(read_thin(each["pin"]) for each in new["files"]))
    arr={k:np.concatenate(v) for k,v in columns.items()}
    m=arr["meta"]
    ord_ids=np.arange(base_end,ordinary_end,dtype=np.int32)
    assert len(ord_ids)==44866 and np.all(m[ord_ids,0]==2)
    worlds=[set(np.unique(z[:,2])) for z in (m[:base_end],m[base_end:ordinary_end],m[ordinary_end:])]
    assert all(not (worlds[i]&worlds[j]) for i,j in ((0,1),(0,2),(1,2)))
    if split is not None:
        assert not set(np.unique(m[ordinary_end:split,2]))&set(np.unique(m[split:,2]))
    assert np.array_equal(m[:,7]-m[:,8],arr["target"])
    expanded=new_pools(m,ordinary_end,old_pools)
    def view(config,pools):
        return SimpleNamespace(config=config,arr=arr,meta=m,targets=arr["target"],ordinary=ord_ids,pools=pools,
                               identity=old_identity+":"+sha(OUT/"ordinary-freeze.json")+(":A" if config=="A" else ":"+prior_index+":"+sha(OUT/"new-cache-index.json")))
    def counts(pools):
        return {f"{room}/{tag}":len(ids) for (room,tag),ids in pools.items()}
    return view("A",old_pools),view("B",expanded),dict(base=old_identity,ordinary=ordinary["index"],
             ordinary_C=len(ord_ids),added_worlds=len(worlds[2]),base_worlds=len(worlds[0]),ordinary_worlds=len(worlds[1]),
             new_C_rows=len(m)-ordinary_end,old_counts=counts(old_pools),expanded_counts=counts(expanded),
             bytes=sum(x.nbytes for x in arr.values()),load_s=perf_counter()-started)


if __name__=="__main__":
    cmd=ArgumentParser()
    cmd.add_argument("--workers",type=int,default=8)
    run(cmd.parse_args().workers)
