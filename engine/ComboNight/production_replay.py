"""Re-execute committed producer worlds and index combat and out-of-combat resource use separately."""
from tape_audit import *

def replay(gen,split,n):
    gate=read(OUT/"tape-audit-gate.json");exe=assets.verify(gate["binary"])
    start,limit=SPLITS[gen+"-"+split];assert 0<n<=limit and n%4==0
    dest=LOG/(gen+"-physical-replay")/split;dest.mkdir(exist_ok=True,parents=True)
    tally=Counter();blocks=[]
    for i in range(0,n,64):
        seeds=range(start+i,min(start+n,start+i+64),4);path=dest/f"{start+i}-{len(seeds)}.json.gz"
        if not path.exists():
            files=[];worlds=[];begin=time.time()
            for seed in seeds:
                receipt=DATA/(gen+"-index")/split/f"{seed}.json";stamp=0
                while not receipt.exists():
                    if time.time()-stamp>90:print("awaiting committed world",seed,flush=True);stamp=time.time()
                    time.sleep(3)
                rec=read(receipt);source=rec["files"][0];files.append(source)
                worlds.extend(load(assets.verify(source)))
            cp=job_cpu();audited=verify(worlds,exe);compact=[];counts=Counter()
            for w,a in zip(worlds,audited):
                keep={k:a[k] for k in ("world","status","hash","settlements","entries","boss_hp","elites","loss","drinks","discarded")}
                keep["actions"]=len(w["tape"]);compact.append(keep);counts.update(worlds=1,actions=len(w["tape"]),settlements=len(a["settlements"]),
                    combat_drinks=a["drinks"][0],outside_drinks=a["drinks"][1],combat_discards=a["discarded"][0],outside_discards=a["discarded"][1])
                counts["status/"+w["status"]]+=1
            dump(path,dict(sources=files,rows=compact,counts=counts,seconds_with_wait=time.time()-begin,replay_cpu_s=job_cpu()-cp))
        block=load(path);tally.update(block["counts"]);blocks.append(assets.entry(path))
        if i%1024==0:print(gen,split,i,tally["settlements"],flush=True)
    assert tally["worlds"]==n
    dump(OUT/f"{gen}-{split}-physical.json",dict(counts=tally,blocks=blocks,binary=gate["binary"],policy=read(OUT/(gen+"-producer.json"))["policy"]))

if __name__=="__main__":replay(sys.argv[1],sys.argv[2],int(sys.argv[3]))
