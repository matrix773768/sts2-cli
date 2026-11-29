"""Deterministic independent shards, shared labels and pilot-only risk selection."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from memory import peak_mib
import random
import subprocess
import time
from common import *

EXE=BUILD/"target/release/d1.exe"
LANES=int(os.environ.get("D11_WORKERS","4"))
PEAK=[]
def seed(*args):
    return hashlib.sha256(("/".join(map(str,("d11-v1",*args)))).encode()).hexdigest()[:16].upper()
def simulate(roots,tag,reps,jobfile):
    rows=[]
    for first in range(0,len(roots),max(1,256//reps)):
        batch=roots[first:first+max(1,256//reps)]
        jobs=[dict(family=str(r["id"]),spec=r["spec"]|dict(seed=seed(tag,r["id"],j))) for r in batch for j in range(reps)]
        jobfile.write_text(json.dumps(jobs))
        env=os.environ.copy();env.pop("D1_CAPTURE_C",None)
        with subprocess.Popen([EXE,previous.W,jobfile,"0","0","off"],stdout=subprocess.PIPE,env=env) as proc:
            out=proc.communicate()[0]
            if proc.returncode:raise RuntimeError(f"simulator exit {proc.returncode}")
            if tag.startswith("pilot"):PEAK.append(peak_mib(int(proc._handle)))
        for j,line in zip(jobs,out.splitlines(),strict=True):
            r=json.loads(line);assert r["seed"]==j["spec"]["seed"] and r["family"]==j["family"]
            if r["terminal"]:
                assert r["opening"]==j["spec"]["hp"] and not r["multiplayer"]
                if (r["end"]>0)!=(r["status"]=="Victory"):
                    r["reason"]=f"engine terminal {r['status']} at {r['end']} HP"
                    r["status"]="terminal_hp_disagreement"
            rows.append({k:r.get(k) for k in ("status","end","end_max","end_gold","end_potions","scaled_stat_delta","steps","reason")}|dict(root=int(r["family"]),seed=r["seed"]))
    return rows

def make(split,index,enc,donors,reg):
    rng=random.Random(seed("root",split,index))
    source=rng.choice(["natural","perturbed","synergy","broad"]);theme="mixed"
    if source in ("natural","perturbed"):
        donor,cards,_=rng.choice(donors);cards=list(cards);family=f"donor-{donor}"
        if source=="perturbed":
            cards.pop(rng.randrange(len(cards)));cards.append((rng.choice(previous.POOL),rng.randrange(2)))
    else:
        family=f"{split}-{index}"
        cards=[(rng.choice(previous.POOL),rng.randrange(2)) for _ in range(rng.randint(10,27))]
        if source=="synergy":
            theme=rng.choice(list(previous.THEMES))
            cards.extend((k,rng.randrange(2)) for k in previous.THEMES[theme].split()*rng.randint(1,2))
    act,variant=reg[enc];mx=rng.choice([75,80,88,96])
    return dict(id=index,family=family,source=source,theme=theme,spec=dict(schema=3,character="Ironclad",ascension=0,
        hp=rng.randint(12,mx),max_hp=mx,act=act,act_variant=variant,encounter=enc,relics=[],potions=[],
        deck=[dict(id=k,upgrade=u) for k,u in sorted(cards)]))
def pool(split):
    slots={"train":range(5),"dev":[5],"confirm":[6],"pilot":[7]}[split]
    return [d for i,d in enumerate(DONORS) if i%8 in slots]
def selected(rs,rows,reps):
    counts=Counter(x["root"] for x in rows if x["status"]=="Defeat")
    ok=Counter(x["root"] for x in rows if x["status"] in ("Defeat","Victory"))
    return [r for r in rs if ok[r["id"]]==reps and 0<counts[r["id"]]<reps]
def training_shard(i,split="train"):
    path=E/f"{split}-{i:03}.gz"
    if path.exists():return
    start=time.perf_counter();rng=random.Random(seed(split,i));base=i*2000
    def root(j):return make(split,base+j,rng.choice(A),pool(split),REG)
    jobfile=BUILD/f"{split}-{i}.json"
    candidates=[root(j) for j in range(32)]
    screen=simulate(candidates,split+"-screen",3,jobfile)
    picked=selected(candidates,screen,3)
    extra=simulate(picked,split+"-target",5,jobfile)
    broad=[root(j+32) for j in range(1000-len(extra))]
    raw=simulate(broad,split+"-broad",1,jobfile)
    save(path,dict(candidates=candidates,screen=screen,broad=broad,chosen=[r["id"] for r in picked],labels=raw+extra,
                   seconds=time.perf_counter()-start))
def panel(item,split):
    domain,enc=item;rank=(A+B+C).index(enc);rng=random.Random(seed(split,enc))
    base=rank*10000;target=3 if split=="confirm" else 1;reps=256 if split=="confirm" else 64
    path=E/f"{split}-{enc}.gz"
    if path.exists():return
    t=time.perf_counter()
    def root(j):return make(split,base+j,enc,pool(split),REG)
    broad=[root(j) for j in range(4 if domain=="A" else 8)] if split=="confirm" else [root(0),root(1)]
    candidates=[root(100+j) for j in range(36 if split=="confirm" else 12)]
    jobfile=BUILD/(split+"-"+enc+".json")
    screen=simulate(candidates,split+"-screen",4,jobfile)
    eligible=selected(candidates,screen,4)
    chosen=rng.sample(eligible,min(target,len(eligible)))
    save(path,dict(domain=domain,enc=enc,broad=broad,candidates=candidates,screen=screen,
                   chosen=[r["id"] for r in chosen],eligible=len(eligible),reps=reps,
                   labels=simulate(broad+chosen,split+"-ref",reps,jobfile),seconds=time.perf_counter()-t))
def stage(tag,items,fn):
    start=time.perf_counter()
    with ThreadPoolExecutor(LANES) as workers:list(workers.map(fn,items))
    save(E/(tag+"-time.json"),dict(wall=time.perf_counter()-start,workers=LANES))
def main(mode):
    assert digest(previous.W)==previous.PIN
    if mode=="pilot":
        t=time.perf_counter();training_shard(0,"pilot")
        save(E/"pilot-time.json",dict(wall=time.perf_counter()-t,workers=1,rust_peak_mib=max(PEAK),python_peak_mib=peak_mib()))
    elif mode=="freeze":
        p=read(E/"pilot-time.json")
        save(E/"freeze.json",dict(core="bb567ce960e4cdacd76b26a294ab0e3c8054845e",infra=PIN,policy=previous.PIN,
            binary=digest(EXE),catalog=digest(E/"catalog.gz"),domains=DOMAINS,first=100000,extension=300000,
            pilot_s=p["wall"],workers=LANES,dev_reps=64,confirm_reps=256,panel_rule="produce.py:panel",
            seed_scheme="d11-v1",producer=digest(Path(__file__)),inits=[19,43],sizes=[128,384,800],
            extension_gate="dev joint NLL falls >=0.01 from 25k to 100k, provisioned cost <180 worker minutes",
            epochs=8,batch=512))
    else:
        f=read(E/"freeze.json");assert f["binary"]==digest(EXE) and f["catalog"]==digest(E/"catalog.gz")
        if mode in ("first","extension"):
            stage(mode,range(100) if mode=="first" else range(100,300),training_shard)
        else:
            items=[(dom,e) for dom,ks in DOMAINS.items() for e in ks if mode=="confirm" or dom=="A"]
            stage(mode,items,lambda item:panel(item,mode))
if __name__=="__main__":
    DONORS=previous.donors();REG=registry();main(sys.argv[1])
