"""D-entry roots, nested condition allocation, and independent Rust rollouts."""
import gzip
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = Path(os.environ.get("D1_OUTPUT", HERE/"evidence")).resolve()
CORE = HERE.parents[1]
BUILD = CORE.parent/"core-d1-build"
EXE = BUILD/"target/release/d1.exe"
W = HERE.parent/"m1-core-l0/w18.f32"
PIN = "9bc8526b94763fcbedbcddc8d3b94ab5748a1935572404d9762cc00c1ff9eea0"
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    with (gzip.open(p,"rt") if p.suffix==".gz" else p.open()) as f:
        return json.load(f)

def save(name, obj):
    path = E/name
    with (gzip.open(path,"xt") if path.suffix==".gz" else path.open("x")) as f:
        json.dump(obj,f,separators=(",",":"),allow_nan=False)

RULES = read(HERE.parent/"m1-core4/cards.json.gz") | read(HERE.parent/"m1-core-l03/evidence/cards-rust.json")
def name(kind):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])","_",kind).upper().removesuffix("_CARD").removesuffix("_STATUS")
mp_source = (BUILD/"crates/sts2-content/src/cards/spec_index.rs").read_text(encoding="utf8")
MP = {name(k) for k in re.findall(r"CardId::(\w+)",mp_source.split("pub fn is_multiplayer_only")[1].split("\n}")[0])}
POOL = sorted(set(read(HERE.parent/"m1-core4/cards.json.gz"))-MP)
THEMES = dict(growth="INFLAME DEMON_FORM SWORD_BOOMERANG TWIN_STRIKE",
              block="BODY_SLAM BARRICADE IMPERVIOUS SHRUG_IT_OFF",
              exhaust="CORRUPTION FEEL_NO_PAIN DARK_EMBRACE TRUE_GRIT BURNING_PACT",
              energy_draw="OFFERING BLOODLETTING BATTLE_TRANCE WHIRLWIND POMMEL_STRIKE")
ENCS = [
 ("UNDERDOCKS",["PUNCH_CONSTRUCT_NORMAL","SEWER_CLAM_NORMAL","PHANTASMAL_GARDENERS_ELITE","SOUL_FYSH_BOSS"]),
 ("HIVE",["BOWLBUGS_NORMAL","TUNNELER_NORMAL","ENTOMANCER_ELITE","KNOWLEDGE_DEMON_BOSS"]),
 ("GLORY",["AXEBOTS_NORMAL","FROG_KNIGHT_NORMAL","MECHA_KNIGHT_ELITE","TEST_SUBJECT_BOSS"])]
OOD = ["SEAPUNK_WEAK","CHOMPERS_NORMAL","FABRICATOR_NORMAL"]
def donors():
    pool=[]
    for file in ["m1-core-l02/evidence/formal-g2.gz","m1-core-l03/evidence/dev-g2.jsonl.gz"]:
        with gzip.open(HERE.parent/file,"rt") as f:
            for d in (json.load(f) if file.endswith("formal-g2.gz") else map(json.loads,f)):
                for b in reversed(d["battles"]):
                    deck=b["deck"]
                    if len(deck)<15 or any(name(k) not in RULES or name(k) in MP or u>1 or ench or aff!="None" for k,u,ench,aff in deck):
                        continue
                    cards=sorted((name(k),u) for k,u,_,_ in deck)
                    counts=Counter(k for k,u in cards)
                    if all((counts-old).total()+(old-counts).total()>=6 for _,_,old in pool):
                        pool.append((d["seed"],cards,counts))
                    break
    return pool

def roots(split,n):
    rng=random.Random(341210+["pilot","train","dev","confirm","ood"].index(split))
    pool=donors()
    partition={"train":0,"dev":1,"confirm":2,"pilot":3,"ood":2}[split]
    group=[p for i,p in enumerate(pool) if i%8 in ([0,1,2,3,4] if partition==0 else [partition+4])]
    roots=[]; seen=set()
    while len(roots)<n:
        source=rng.choice(["natural","perturbed","synergy","broad"])
        theme="mixed"
        if source in ("natural","perturbed"):
            donor,cards,_=rng.choice(group)
            cards=list(cards)
            family=f"donor-{donor}"
            if source=="perturbed":
                cards.pop(rng.randrange(len(cards)))
                cards.append((rng.choice(POOL),rng.randrange(2)))
        else:
            theme=rng.choice(list(THEMES)) if source=="synergy" else "mixed"
            cards=[(rng.choice(POOL),rng.randrange(2)) for _ in range(rng.randint(10,27))]
            if theme!="mixed":
                cards.extend((k,rng.randrange(2)) for k in THEMES[theme].split()*rng.randint(1,2))
            family=f"{split}-{len(roots)}"
        a=rng.randrange(3); variant,es=ENCS[a]
        enc=OOD[a] if split=="ood" else rng.choice(es)
        mx=rng.choice([75,80,88,96]); hp=rng.randint(12,mx)
        signature=(tuple(sorted(cards)),enc,hp,mx)
        if signature in seen:continue
        seen.add(signature)
        spec=dict(act=a+1,act_variant=variant,ascension=0,character="Ironclad",schema=3,encounter=enc,
                  hp=hp,max_hp=mx,relics=[],potions=[],deck=[dict(id=k,upgrade=u) for k,u in sorted(cards)])
        roots.append(dict(id=len(roots),family=family,source=source,theme=theme,spec=spec))
    return roots

def seed(tag,i,j):
    return hashlib.sha256(f"core-d1-v1/{tag}/{i}/{j}".encode()).hexdigest()[:16].upper()

def simulate(tag, rs, reps, capture=False):
    path=BUILD/"batch.json"
    start=time.perf_counter()
    statuses=Counter(); steps=0; hands=set()
    with gzip.open(E/(tag+".jsonl.gz"),"xt",compresslevel=3) as out:
        for first in range(0,len(rs),max(1,256//reps)):
            batch=rs[first:first+max(1,256//reps)]
            jobs=[dict(family=str(r["id"]),spec=r["spec"]|dict(seed=seed(tag,r["id"],j))) for r in batch for j in range(reps)]
            path.write_text(json.dumps(jobs))
            env=os.environ.copy()
            if capture:env["D1_CAPTURE_C"]="1"
            else:env.pop("D1_CAPTURE_C",None)
            proc=subprocess.run([EXE,W,path,"0","0","off"],capture_output=True,check=True,env=env)
            for job,line in zip(jobs,proc.stdout.splitlines(),strict=True):
                r=json.loads(line)
                assert r["seed"]==job["spec"]["seed"] and r["family"]==job["family"]
                if r["terminal"]:
                    assert not r["multiplayer"] and r["opening"]==job["spec"]["hp"]
                r["root"]=int(r.pop("family"))
                for k in ("deck","trace","fixture","multiplayer","encode_s","infer_s"):
                    r.pop(k,None)
                if r.get("c") is None:r.pop("c",None)
                if r.get("opening_hand"):
                    digest=hashlib.sha256(json.dumps(r.pop("opening_hand")).encode()).hexdigest()[:16]
                    r["hand_hash"]=digest
                    if r["root"]==0:hands.add(digest)
                steps+=r.get("steps",0);statuses[r["status"]]+=1
                out.write(json.dumps(r,separators=(",",":"))+"\n")
    return dict(seconds=time.perf_counter()-start,steps=steps,status=dict(statuses),root0_hands=len(hands),
                roots=len(rs),families=len({r["family"] for r in rs}),encounters=len({r["spec"]["encounter"] for r in rs}),reps=reps)

def main(mode):
    E.mkdir(exist_ok=True,parents=True)
    assert sha(W)==PIN
    if mode=="pilot":
        rs=roots("pilot",48)
        save("pilot-roots.gz",rs)
        save("pilot.json",simulate("pilot",rs,4))
    elif mode=="freeze":
        pilot=read(E/"pilot.json")
        seconds=pilot["seconds"]/192
        # Reserve 20 worker minutes for preparation, fitting and inference.
        n=min(60000,max(100,int(1200/(seconds*1.4)/3.9)//100*100))
        protocol=dict(n=n,dev=[32,64],confirm=[128, min(256,max(96,n//90))],ood=[12,64],
                      core="def666502e57c48f71c438bdb0d1a820837b6268",infra="e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61",
                      exe=sha(EXE),policy=PIN,generator=sha(Path(__file__)),model=sha(HERE/"fit.py"),seed_scheme="core-d1-v1/tag/root/rep",
                      v2_design="2 audited encounters x 4 starter variants x 24 independent runs; first reached C",fit_seeds=[11,29],epochs=24,batch=256,severe_hp=20,min_survivors=10)
        for tag in ("train","dev","confirm","ood"):
            save(tag+"-roots.gz",roots(tag,n if tag=="train" else protocol[tag][0]))
        save("freeze.json",protocol)
    else:
        p=read(E/"freeze.json");assert sha(EXE)==p["exe"]
        for tag,split,reps in [("broad","train",1),("mixed","train",10),("repeated","train",100)]+[(t,t,p[t][1]) for t in ("dev","confirm","ood")]:
            rs=read(E/(split+"-roots.gz"))
            if split=="train":rs=rs[:p["n"]//reps]
            stats=simulate(tag,rs,reps)
            save(tag+"-cost.json",stats)
            print(tag,stats,flush=True)
if __name__=="__main__":main(sys.argv[1])



