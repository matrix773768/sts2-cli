"""Select one physical root per world. No candidate outcomes enter root or goal selection."""
from collections import Counter,defaultdict,deque
import json,tempfile
from survey import *
from archive import unpack,record

def exclusions():
    excluded=set(held_worlds())
    for f in ("eval-lock.json","replication-eval-lock.json"):
        lock=js(assets.resolve("experiment-logs/rep9c0-v1/"+f));excluded.update(lock["donors"]+lock["full"])
    lock=js(assets.resolve("experiment-logs/rep9c1-scale-v1/design.json"))
    for k in ("dev","confirm"):
        v=lock[k];excluded.update(range(v["start"],v["start"]+v["donors"]))
        excluded.update(range(v["start"]+lock["full_offset"],v["start"]+lock["full_offset"]+v["full"]))
    for panel in ("natural","confirmation","historical","historical-suffix"):
        excluded.update(s["world"] for s in gz(assets.resolve("experiment-logs/rep9d0-hp-v2/"+panel+".json.gz")))
    excluded.update(r["world"] for r in gz(assets.resolve("tactical-labels/rep9c0-v1/validation-routes.json.gz")))
    return excluded

def limits(part,source):
    n=({"learning":384,"validation":768} if source=="natural" else {"learning":384,"validation":128})[part]
    return {"B":n//4,"C":3*n//4}

def design():
    cfg=dict(freeze="0b6da65",models=dict(latest=PIN,adapter=HEAD),grid=GRID,
        natural_seed_start=3771000000,donors={"learning":800,"validation":1600},
        quotas={s:{p:limits(p,s) for p in ("learning","validation")} for s in ("historical","natural")},
        A="Latest greedy once",B="9 independent categorical draws per root, true softmax(logit/1.5) at each decision; isolated Actor RNG",
        C="frozen dynamic-demand head greedy once per assigned grid point",
        evaluation="first successor pre-draw C or true terminal; all simulations retained; no continuation",
        endpoint="separate live C, terminal win and death. Local frontier is maximize damage/minimize gross loss; death ineligible",
        coverage="observed pooled A+B+C nondominated (A,L) cells separately by endpoint; effective novelty counts nondominated cells absent from A",
        random="fixed native world replay; no posterior estimate",partition="9B.1 frozen world/family salt; disjoint indices",
        public_eligibility="B requires player play menu after setup. C uses selected pre-draw callback, including setup suspensions and multiple taps in one native step")
    p=OUT/"contract.json"
    if not p.exists():
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",dir=OUT,delete=False) as f:
            json.dump(cfg,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write("\n")
        Path(f.name).replace(p)
    assert js(p)==cfg
    return cfg

def choose(item,part,source,kind):
    root=item["root"];ep=item["episode"];world=root["seed"];h=ep["policy"]["pct"]
    if kind=="C":
        # Reach the predetermined draw ordinal along a fixed reference prefix.
        taps=[i for i,(_,c) in enumerate(ep["boundaries"]) if c["draw"]>=0]
        pick=int(stable("C ordinal",world)[:8],16)%3
        if pick>=len(taps):return None
        j=resume_job(root,ep,taps[pick],rng=world)
        anchor=j["restore_c"]["state"]
    else:
        s=ep["steps"][0]
        if not any(a=="EndTurn" for a in s["menu"]) or s["board"]["choice"] is not None:return None
        j=fight(root,h,witness=True);j["script"]=[]
        anchor=dict(board=expanded(s["board"],ep["cards"]),menu=s["full_menu"])
    return dict(world=world,kind=kind,source=source,part=part,family=root.get("ancestor","world/"+str(world)),
        root=root,job=j,build=ep["build"],anchor=stable(anchor),ref_episode=ep["id"])

def natural():
    cfg=design();ds=Dataset();exclude=exclusions()|{w for w, in ds.db.execute("select distinct world from root")};ds.close()
    seeds=[];counts=Counter();world=cfg["natural_seed_start"]
    while any(counts[k]<v for k,v in cfg["donors"].items()):
        p=split(world)
        if counts[p]<cfg["donors"][p]:
            assert world not in exclude;seeds.append(world);counts[p]+=1
        world+=1
    candidates=[];chosen=Counter();stats=Counter()
    with workers(scratch=OUT) as w:
        for off in range(0,len(seeds),32):
            jobs=[dict(fulljob(s),record_roots=True) for s in seeds[off:off+32]]
            for j,r in zip(jobs,run(w,jobs),strict=True):
                assert not r["interventions"]
                es=[e for e in r.get("entries",[]) if e["room"] in ("Normal","Weak","Elite","Boss")]
                if not es:stats["no_combat"]+=1;continue
                seed=j["seed"];part=split(seed)
                def stratum(e):return part,e["act"],e["room"],e["boss"]
                e=min(es,key=lambda e:(chosen[stratum(e)],stable("entry",seed,e["floor"],e["enc"])))
                chosen[stratum(e)]+=1
                candidates.append(dict(e,seed=seed,prefix=r["tape"][:e["pos"]],assist=False,id=stable("survey",seed,e["floor"])))
    panel=[];n=Counter()
    with workers(exe=FROZEN,scratch=OUT) as w:
        for off in range(0,len(candidates),24):
            pending=[]
            for root in candidates[off:off+24]:
                world=root["seed"];part=split(world);kind="B" if int(stable("kind",world)[:8],16)%4==0 else "C"
                if n[part,kind]<limits(part,"natural")[kind]:pending.append((root,part,kind))
            if not pending:continue
            jobs=[fight(r,0,witness=True,effect_events=True) for r,_,_ in pending]
            for (root,part,kind),j,row in zip(pending,jobs,run(w,jobs),strict=True):
                if n[part,kind]>=limits(part,"natural")[kind]:continue
                assert row["valid"];item=unpack(record(root,"latest","reference",j,row,"frozen-9d0"))
                v=choose(item,part,"natural",kind);stats["screened_"+kind]+=1
                if v:panel.append(v);n[part,kind]+=1
    zipout(OUT/"natural.json.gz",panel);save(OUT/"natural-screen.json",dict(donors=counts,screen=stats,kept={str(k):v for k,v in n.items()}))

def historical():
    design();ds=Dataset();excluded=exclusions();panel=[];used=set();n=Counter();screen=Counter()
    groups=defaultdict(list)
    for ep,root,w,f,part,act,enc in ds.db.execute("""select e.id,r.id,r.world,r.family,e.part,r.act,r.enc from episode e join root r on e.root=r.id where e.source='reference'"""):
        if w not in excluded:groups[part,act,enc].append((stable("hist",ep),ep,w,f))
    queues={k:deque(sorted(v)) for k,v in groups.items()}
    while queues and any(n[p,k]<v for p in ("learning","validation") for k,v in limits(p,"historical").items()):
        for key in sorted(list(queues)):
            part=key[0];queue=queues[key];_,eid,w,f=queue.popleft()
            if not queue:del queues[key]
            kind="B" if int(stable("kind",w)[:8],16)%4==0 else "C"
            if n[part,kind]>=limits(part,"historical")[kind] or w in used:continue
            assert split(w)==part
            item=ds.source(part,eid);v=choose(item,part,"historical",kind);screen[kind]+=1
            if v:v["family"]=f;panel.append(v);n[part,kind]+=1;used.add(w)
    ds.close();zipout(OUT/"historical.json.gz",panel);save(OUT/"historical-screen.json",dict(screen=screen,kept={str(k):v for k,v in n.items()}))
if __name__=="__main__":(natural if sys.argv[1]=="natural" else historical)()
