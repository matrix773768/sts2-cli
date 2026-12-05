"""Bit-preserving ragged v2 feature cache. No learned values are cached."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from itertools import islice
from pathlib import Path
import argparse
import os
import time

import numpy as np
import torch

from study_paths import ARCH, BASE, INDEX, OUT, RAW, RULES, SCHEMA, TWO_A, V2, cutoff, read, seal, sha, stamp
from corpus_io import G, N, NATURAL, DEPLOYED, manifest, branch_shard, legacy_shard
from public_v2 import BatchV2, PublicEncoder
from temporal_features import ROW_TENSOR_WIDTH, WINDOWS
from condition_features import CONDITION_WIDTH, EVENTS

CACHE=RAW/"features"
SHARDS=48


class Bank:
    def __init__(self,shape):
        self.shape=shape
        self.rows=[np.zeros(shape,np.float32)]
        self.map={self.rows[0].tobytes():0}

    def insert(self,row):
        key=row.tobytes()
        i=self.map.get(key)
        if i is None:
            i=len(self.rows)
            self.rows.append(row.copy())
            self.map[key]=i
        return i

    def array(self):
        return np.stack(self.rows)


def encode(block):
    n,kind,refs,identity,asset=block
    path=CACHE/f"{kind}-{n:04}.npz"
    meta_path=path.with_suffix(".json")
    if path.exists() and meta_path.exists():
        note=read(meta_path)
        assert note["identity"]==identity and note["sha256"]==sha(path)
        return note
    from pipeline import p
    torch.set_num_threads(1)
    t=time.perf_counter()

    entities,res,slots,pointers,meta,target=[],[],[],[],[],[]
    width=ROW_TENSOR_WIDTH
    bank_win=Bank((WINDOWS+1,width))
    bank_cond=Bank((len(EVENTS),CONDITION_WIDTH))
    bank_weight=Bank((2*WINDOWS+1,))
    bank_card=None
    source=(item for ref in refs for item in (legacy_shard(ref) if kind=="natural" else branch_shard(ref,asset)))
    encoder=PublicEncoder()
    lengths=[0,0,0]
    max_shape=[0,0,0]
    old_owner=None
    card_map=[]
    while items:=list(islice(source,160)):
        boards,decks,loss,metadata=zip(*items,strict=True)
        b=encoder.prepare_pairs(boards,decks).batch
        old,ii,ri,ww,win,mv,alive,cond=(a.numpy() for a in
            (b.table,b.indices,b.rows,b.weights,b.windows,b.moves,b.alive,b.conditions))
        if bank_card is None: bank_card=Bank((old.shape[1],))
        if old_owner is not encoder.rows:
            old_owner=encoder.rows; card_map=[]
        card_map.extend(bank_card.insert(x) for x in old[len(card_map):])
        remap=np.asarray(card_map,np.int32)
        for i,board in enumerate(boards):
            at=len(np.flatnonzero(ii[i]))
            nr=int(np.count_nonzero(ww[i,-1]))
            ne=len(board["enemies"])
            assert ii[i,:at].all() and not ii[i,at:].any()
            row_ids=remap[ii[i,:at]]
            r=np.asarray([(ri[i,j],bank_weight.insert(ww[i,:,j])) for j in range(nr)],np.int32).reshape(nr,2)
            s=np.asarray([(bank_win.insert(win[i,j]),bank_cond.insert(cond[i,j]),*mv[i,j].tolist(),
                           int(alive[i,j])) for j in range(ne)],np.int32).reshape(ne,8)
            pointers.append((*lengths,at,nr,ne))
            lengths=[lengths[0]+at,lengths[1]+nr,lengths[2]+ne]
            max_shape=[max(a,b) for a,b in zip(max_shape,(at,nr,ne))]
            entities.append(row_ids);res.append(r);slots.append(s)
        meta.extend(metadata);target.extend(loss)
    if bank_card is None:
        return None
    values=dict(card=bank_card.array(),win=bank_win.array(),cond=bank_cond.array(),weight=bank_weight.array(),
                entity=np.concatenate(entities),resource=np.concatenate(res),slot=np.concatenate(slots),
                ptr=np.asarray(pointers,np.int32),meta=np.asarray(meta,np.int64),target=np.asarray(target,np.float32))
    tmp=path.with_suffix(".partial")
    path.parent.mkdir(parents=True,exist_ok=True)
    with tmp.open("wb") as stream: np.savez(stream,**values)
    tmp.replace(path)
    note=dict(file=path.relative_to(RAW).as_posix(),sha256=sha(path),identity=identity,
              rows=len(target),sizes={k:list(v.shape) for k,v in values.items()},
              bytes=path.stat().st_size,seconds=time.perf_counter()-t,maxima=max_shape)
    seal(meta_path,note)
    return note


def run(workers):
    t=time.perf_counter()
    data,cat=manifest()
    v=read(V2/"archive.json")
    policy=dict(base=BASE,raw_index=sha(INDEX),raw_catalog=data["legacy_catalog"],
                proof=sha(TWO_A/"native-proof-index.json.gz"),production=data["identity"],
                split="world-preserving train only",schema=SCHEMA,architecture=ARCH,rules=RULES,
                policy="U5313+old C+O96",target="HP at C minus actual native terminal HP",
                encoder=v["code_sha256"],format="ragged fp32 v1, natural G deployments removed from N by alias")
    contract=seal(OUT/"cache-contract.json",policy)
    saved=OUT/"cache-index.json"
    if saved.exists():
        index=read(saved)
        assert index["identity"]==contract
        assert all(sha(RAW/z["file"])==z["sha256"] for z in index["files"])
        print("Existing complete cache verified",index["rows"],flush=True)
        return
    work=[]
    for kind,refs in (("paired",data["shards"]),("natural",cat["natural"])):
        for i in range(0,len(refs),SHARDS):
            work.append((i//SHARDS,kind,refs[i:i+SHARDS],contract,data["identity"]))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending=[pool.submit(encode,w) for w in work]
        formed=[]
        for f in as_completed(pending):
            result=f.result()
            if result is not None: formed.append(result)
            if len(formed)%8==0:
                print("Cache",len(formed),"/",len(work),"C",sum(m["rows"] for m in formed),flush=True)
    result=dict(identity=contract,files=sorted(formed,key=lambda m:m["file"]),wall=time.perf_counter()-t,
                rows=sum(x["rows"] for x in formed),bytes=sum(x["bytes"] for x in formed))
    seal(OUT/"cache-index.json",result)
    print("Cache done",result["rows"],result["bytes"],result["wall"],flush=True)


def offsets(x,shape):
    return np.zeros(shape,dtype=x.dtype)


class Cache:
    """Merge banks once and use vectorized ragged assembly across shuffled rows."""
    def __init__(self,*,verify=True):
        info=read(OUT/"cache-index.json")
        assert info["identity"]==sha(OUT/"cache-contract.json")
        self.identity=sha(OUT/"cache-index.json")
        meta=info["files"]
        names=list(meta[0]["sizes"])
        dims={k:[sum(z["sizes"][k][0] for z in meta),*meta[0]["sizes"][k][1:]] for k in names}
        refs=("card","win","cond","weight","entity","resource","slot","ptr","meta","target")
        with np.load(RAW/meta[0]["file"],allow_pickle=False) as first:
            self.arr={k:offsets(first[k],dims[k]) for k in refs}
        at=Counter()
        for z in meta:
            q=RAW/z["file"]
            if verify and sha(q)!=z["sha256"]: raise ValueError(q)
            with np.load(q,allow_pickle=False) as d:
                current={k:d[k] for k in refs}
            current["entity"]+=at["card"]
            current["resource"][:,1]+=at["weight"]
            current["slot"][:,0]+=at["win"];current["slot"][:,1]+=at["cond"]
            current["ptr"][:,:3]+=list(at[k] for k in ("entity","resource","slot"))
            for k,a in current.items():
                self.arr[k][at[k]:at[k]+len(a)]=a
                at[k]+=len(a)
        self.meta=self.arr["meta"]
        self.targets=self.arr["target"]
        self.maxima=np.max(self.arr["ptr"][:,3:],axis=0).tolist()
        self.pools={}
        # Natural G aliases are keyed by source world, physical entrance and
        # its original C ordinal. Every matched natural C is removed from N.
        m=self.meta
        aliases={tuple(row) for row in m[m[:,5]==DEPLOYED,2:5].tolist()}
        assert len(aliases)==65345
        natural=np.flatnonzero(m[:,5]==NATURAL)
        skip=np.asarray([i for i,row in zip(natural,m[natural,2:5].tolist(),strict=True) if tuple(row) in aliases])
        assert len(skip)==len(aliases)
        okay=(m[:,1]==N);okay[skip]=False
        for room in (0,1):
            groups=np.flatnonzero((m[:,0]==room)&(m[:,5]==DEPLOYED))
            assert np.all(m[groups[:,None]+np.arange(4),1]==G)
            assert np.all(m[groups[:,None]+np.arange(4),2]==m[groups,2][:,None])
            self.pools[room,"G"]=groups
            self.pools[room,"N"]=np.flatnonzero((m[:,0]==room)&okay)
        assert sum(len(self.pools[r,"G"]) for r in (0,1))==65345
        self.aliases=len(skip)
        self.bytes=sum(a.nbytes for a in self.arr.values())

    def batch(self,ids,device="cpu"):
        p=self.arr["ptr"][ids]
        def gather(key,i,at_least=1):
            width=max(at_least,int(p[:,3+i].max()))
            a=np.arange(width)
            mask=a[None,:]<p[:,3+i,None]
            rows=p[:,i,None]+a[None,:]
            return self.arr[key][np.where(mask,rows,0)],mask
        ent,em=gather("entity",0)
        ent=np.where(em,ent,0)
        table,inv=np.unique(np.concatenate((np.zeros(1,ent.dtype),ent.ravel())),return_inverse=True)
        inv=inv[1:]
        res,rm=gather("resource",1)
        slot,sm=gather("slot",2,0)
        ar=self.arr
        windows=ar["win"][np.where(sm,slot[...,0],0)]
        conditions=ar["cond"][np.where(sm,slot[...,1],0)]
        weights=ar["weight"][np.where(rm,res[...,1],0)].transpose(0,2,1).copy()
        moves=np.where(sm[...,None],slot[...,2:7],0).astype(np.int64)
        alive=(slot[...,7]!=0)&sm
        tensors=[ar["card"][table],inv.reshape(ent.shape).astype(np.int32),np.where(rm,res[...,0],0).astype(np.int64),
                 weights,windows,moves,alive,conditions]
        rows=[torch.from_numpy(a) for a in tensors]
        batch=BatchV2(rows[0],rows[1],1+slot.shape[1],*rows[2:])
        y=torch.from_numpy(self.targets[ids])
        if device!="cpu": batch,y=batch.to(device),y.to(device)
        return batch,y

if __name__=="__main__":
    cmd=argparse.ArgumentParser()
    cmd.add_argument("--workers",type=int,default=7)
    run(cmd.parse_args().workers)
