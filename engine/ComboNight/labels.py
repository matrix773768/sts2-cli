"""Bind use, first target and order to visible native instances through the end of the turn."""
from collections import defaultdict
from wire import *
def labels(worlds):
    ctable=[];etable=[];cm={};em={};out=[];counts=defaultdict(int)
    def intern(x,table,m):
        k=tuple(x)
        if k not in m:m[k]=len(table);table.append(x)
        return m[k]
    for w in worlds:
        observations=w["obs"];groups=defaultdict(list)
        for row in observations:groups[(w.get("entries",{}).get(row[0],row[1]),row[2])].append(row)
        encoded=[]
        for group in groups.values():
            future=[]
            for step,floor,turn,action,b in reversed(group):
                menu={a:(s,t) for a,s,t in b["legal"]};slot,target=menu[action]
                if slot>=0:
                    future.insert(0,(b["uids"][slot],b["enemy_ids"][target] if target>=0 else None))
                first={}
                for i,(uid,tar) in enumerate(future):first.setdefault(uid,(i,tar))
                order=[];targets=[]
                for uid in b["uids"]:
                    use,enemy=first.get(uid,(-1,None));order.append(use)
                    targets.append(b["enemy_ids"].index(enemy) if enemy in b["enemy_ids"] else -1)
                assert len(set(b["uids"]))==len(order)==len(b["c"])
                encoded.append([step,floor,turn,action,b["g"],[intern(x,ctable,cm) for x in b["c"]],[intern(x,etable,em) for x in b["e"]],b["uids"],b["enemy_ids"],order,targets,b["legal"]])
                pos=sum(o>=0 for o in order);counts["decisions"]+=1;counts["instances"]+=len(order);counts["used"]+=pos
                counts["target"]+=sum(t>=0 for t in targets);counts["pairs"]+=pos*(pos-1)//2
        out.append(dict(world=w["world"],rows=sorted(encoded,key=lambda x:x[0])))
    return dict(cards=ctable,enemies=etable,worlds=out,counts=counts)
def extract(split,nshards):
    source=ASSET/"trajectories/rep12a-v1"/split
    paths=sorted(source.glob("*.gz"))[:nshards];dest=DATA/"teacher"/split
    def one(p):
        output=dest/p.name
        if output.exists():return
        group=load(p)
        # Ignore unresolved battle suffixes in both losses and settlement assertions.
        jobs=[];want=[]
        for w in group:
            f=w["settled"];end=f[-1]["actions"][-1][0]+1 if f else 0
            jobs.append(dict(seed=w["world"],native_tape=w["tape"][:end]));want.append(f)
        traced=simulate(jobs,TEACH)
        for w,fs in zip(traced,want):
            assert w["settlements"]==[[f["actions"][-1][0],f["hp"]] for f in fs],(p,w["world"])
            assert [(r[0],r[3]) for r in w["obs"]]==[(a[0],a[1]) for f in fs for a in f["actions"]]
        pack=labels(traced);pack.update(fights=sum(map(len,want)),source=p.name,continuation="U5313")
        dump(output,pack)
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        for i,_ in enumerate(pool.map(one,paths)):
            if i%32==0:print(split,i,len(paths),flush=True)
if __name__=="__main__":extract(sys.argv[1],int(sys.argv[2]))
