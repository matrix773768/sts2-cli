"""Public-only numerical representation shared by the trainer and live policy."""
from functools import lru_cache
import json, re, zlib
from pathlib import Path
import numpy as np
REPO=Path(__file__).resolve().parents[2]
ROOM=["Ancient","Unknown","Monster","Elite","RestSite","Shop","Treasure","Boss","Unassigned"]
RULES={k:json.loads((REPO/"localization_eng"/(k+".json")).read_bytes()) for k in ("cards","relics","potions","monsters")}
def tok(x):
    return 1+zlib.crc32(x.encode())%4095
def rule_key(name):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])","_",name).upper()
def sketch(text):
    v=np.zeros(16,np.float32)
    for word in re.findall(r"[a-zA-Z0-9_]+",text.lower()):
        h=zlib.crc32(word.encode());v[h%16]+=1 if h&16 else -1
    return v/max(1,np.linalg.norm(v))
@lru_cache(maxsize=4096)
def entity(group,name,props,counter,slot):
    c=json.loads(props);names=["cards","relics","potions"]
    tags=[tok(f"{group}/{name}"),tok("group"+str(group))]
    for key in ("card_type","target","cost_modifiers","enchantments","variables","affliction","keywords","tags"):
        if key in c:tags.append(tok(key+json.dumps(c[key],separators=(",",":"))))
    numbers=[c.get(k,0)/d for k,d in zip(("level","cost","base_cost","damage","block","replay"),(2,3,3,12,12,2))]
    numbers.extend([counter is not None,(counter or 0)/10,slot/4])
    desc=RULES[names[group]].get(rule_key(name)+".description","")
    return (np.array(tags+[0]*(10-len(tags)),dtype=np.int16),
            np.array([*numbers,*sketch(desc)],np.float32),group)
@lru_cache(maxsize=16)
def boss_features(name):
    key=(name or "").removesuffix("_BOSS")
    names=("KIN_FOLLOWER","KIN_PRIEST") if key=="THE_KIN" else (key,)
    moves=[k.split(".")[2] for k in RULES["monsters"] if k.endswith(".title") and ".moves." in k and k.split(".")[0] in names]
    return tok("boss/"+str(name)),sketch(" ".join(moves).replace("_"," "))
def graph(nodes,pos,moves):
    # Resolve coordinates on the connected graph. Some generated points were pruned.
    if not nodes:return empty_graph()
    start=min(range(len(nodes)),key=lambda i:nodes[i][0][1])
    def walk(roots):
        seen=set();stack=list(roots)
        while stack:
            i=stack.pop()
            if i not in seen:seen.add(i);stack.extend(nodes[i][2])
        return seen
    if moves:roots=tuple(moves)
    elif pos is None:roots=tuple(nodes[start][2])
    else:
        loc=[i for i in walk([start]) if nodes[i][0]==list(pos)]
        if not loc:loc=[i for i,n in enumerate(nodes) if n[0]==list(pos) and n[2]]
        roots=tuple(dict.fromkeys(k for i in loc for k in nodes[i][2]))
    if not roots:return empty_graph()
    reach=sorted(walk(roots),key=lambda i:(nodes[i][0][1],i))
    weight={i:1/len(roots) for i in roots}
    depths={i:0 for i in roots}
    out=[]
    for i in reach:
        (x,y),room,children=nodes[i];deg=len(children)
        for child in children:
            assert nodes[child][0][1]>y
            depth=depths[i]+1
            assert depths.get(child,depth)==depth
            depths[child]=depth;weight[child]=weight.get(child,0)+weight[i]/deg
        out.append((1+ROOM.index(room),x/7,y/16,deg/3,weight[i],depths[i],float(i in roots)))
    layers={}
    for i in reach:layers.setdefault(depths[i],[]).append(i)
    length=len(layers);width=max(map(len,layers.values()))
    attr=np.zeros((length,width,7),np.float32);adj=np.zeros((length,width,width),np.float32)
    lane={i:j for row in layers.values() for j,i in enumerate(row)}
    for i,props in zip(reach,out):
        level=depths[i];j=lane[i];attr[level,j]=props
        for u in nodes[i][2]:adj[level,j,lane[u]]=1/len(nodes[i][2])
    return attr,adj
def empty_graph():
    return np.zeros((1,1,7),np.float32),np.zeros((1,1,1),np.float32)
class Family:
    def __init__(self,cards,maps):
        self.entities=[entity(0,c["kind"],json.dumps(c,sort_keys=True),None,-1) for c in cards]
        self.maps=maps;self.graphs={};self.gear={}
    def state(self,s):
        ids=list(s["deck"])
        equip=[(1,k,n,-1) for k,n in s["relics"]]+[(2,k,None,slot) for k,slot in zip(s["potions"],s["slots"],strict=True)]
        for key in equip:
            if key not in self.gear:
                g,k,c,i=key;self.gear[key]=len(self.entities);self.entities.append(entity(g,k,"{}",c,i))
            ids.append(self.gear[key])
        pos=tuple(s["pos"]) if s["pos"] is not None else None
        k=s["map"],pos,tuple(s["moves"])
        if k not in self.graphs:self.graphs[k]=graph(self.maps[k[0]],k[1],k[2])
        resource=np.array([s["hp"]/100,s["max"]/100,s["hp"]/max(1,s["max"]),s["gold"]/200,
                           s["floor"]/16,(pos or (-1,-1))[0]/7,(pos or (-1,-1))[1]/16,s["cap"]/4],np.float32)
        return (np.asarray(ids,np.int16),self.graphs[k],resource,*boss_features(s["boss"]),tok("phase/"+s["phase"]))
    def finish(self):
        t,n,g=zip(*self.entities);self.bank=(np.stack(t),np.stack(n),np.array(g));self.maps=None;self.graphs=None;self.entities=None;self.gear=None

def batch(items):
    b=len(items);e=max(len(s[0]) for f,s in items);l=max(s[1][0].shape[0] for f,s in items);w=max(s[1][0].shape[1] for f,s in items)
    tags=np.zeros((b,e,10),np.int32);nums=np.zeros((b,e,25),np.float32);types=np.full((b,e),3,np.int32)
    maps=np.zeros((b,l,w,7),np.float32);adj=np.zeros((b,l,w,w),np.float32)
    res=[];boss=[];moves=[];phase=[]
    for i,(f,(ids,mp,rs,bs,bm,ph)) in enumerate(items):
        nt,nn,ng=f.bank;t=len(ids)
        tags[i,:t]=nt[ids];nums[i,:t]=nn[ids];types[i,:t]=ng[ids];attr,edges=mp;h,width=attr.shape[:2];maps[i,:h,:width]=attr;adj[i,:h,:width,:width]=edges
        res.append(rs);boss.append(bs);moves.append(bm);phase.append(ph)
    return tags,nums,types,maps,adj,np.stack(res),np.asarray(boss,np.int32),np.stack(moves),np.asarray(phase,np.int32)
