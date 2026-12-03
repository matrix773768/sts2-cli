"""Lossless compact training cache. Preserve the REP-11A world and state sampler."""
import os,pickle,struct,zlib
import numpy as np
from settings import LOG,START

COMPACT=LOG/"natural-packed-v1"
COMPACT.mkdir(exist_ok=True)
def pack_graph(graph):
    attr,edges=graph
    l,w=attr.shape[:2]
    return struct.pack("<HH",l,w)+zlib.compress(attr.tobytes()+edges.tobytes(),1)
def unpack_graph(blob):
    l,w=struct.unpack("<HH",blob[:4])
    numbers=np.frombuffer(zlib.decompress(blob[4:]),np.float32)
    n=l*w*7
    return numbers[:n].reshape(l,w,7),numbers[n:].reshape(l,w,w)
class World:
    __slots__=("shard","bank","start","n","chosen","y","boss","moves")
    def __init__(self,shard,entry):
        self.shard=shard
        first,last,self.start,self.n,self.chosen,self.y,self.boss,self.moves=entry
        self.bank=tuple(a[first:last] for a in shard["bank"])
    def draw(self,rng):
        if self.chosen and rng.randrange(2):
            k=self.start+self.n+rng.randrange(self.chosen)
        else:k=self.start+rng.randrange(self.n)
        d=self.shard
        begin,end=d["offsets"][k:k+2]
        g=unpack_graph(d["graphs"][d["graph_id"][k]])
        s=(d["ids"][begin:end],g,d["res"][k],self.boss,self.moves,d["phase"][k])
        return (self,s),self.y
def compact_file(path):
    dest=COMPACT/path.name
    if dest.exists():return
    with path.open("rb") as f: rows=pickle.load(f)
    banks=[[],[],[]];bank_n=0;entries=[];graphs=[];graph_id=[];ids=[];offsets=[0];res=[];phase=[]
    for w,part,boss,f,y,nat,after,cf,base,site in rows:
        if part!="train" or y is None:continue
        start=len(res);length=len(f.bank[0])
        for target,a in zip(banks,f.bank):target.append(a)
        graph_lookup={}
        for s in [*nat,*after]:
            if id(s[1]) not in graph_lookup:
                graph_lookup[id(s[1])]=len(graphs);graphs.append(pack_graph(s[1]))
            graph_id.append(graph_lookup[id(s[1])])
            ids.append(s[0]);offsets.append(offsets[-1]+len(s[0]))
            res.append(s[2]);phase.append(s[5])
        entries.append((bank_n,bank_n+length,start,len(nat),len(after),y,nat[0][3],nat[0][4]))
        bank_n+=length
    shard=dict(bank=tuple(np.concatenate(a) for a in banks),entries=entries,graphs=graphs,
               graph_id=np.array(graph_id,np.int32),ids=np.concatenate(ids),offsets=np.array(offsets,np.int32),
               res=np.stack(res),phase=np.array(phase,np.int32))
    temp=dest.with_suffix(".tmp")
    with temp.open("wb") as f:pickle.dump(shard,f,protocol=5)
    os.replace(temp,dest)
def load_training(increment):
    worlds=[]
    paths=[COMPACT/f"{w}.json.pkl" for w in range(START-65536,START+increment,16)]
    for p in paths:
        with p.open("rb") as f:shard=pickle.load(f)
        worlds.extend(World(shard,e) for e in shard.pop("entries"))
    assert 0 < len(worlds) <= (65536+increment)*7//8
    return worlds
