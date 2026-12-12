"""Common-stage full-HP checks from exact live map prefixes using TP8 pooled FULL."""
from rl2_env import ASSET,JOB,END,POLICY,read,save,pin,open_pin,active
import sys
from hashlib import sha256
from collections import defaultdict,Counter
from time import perf_counter
import gzip
import orjson
import numpy as np
import tp8_run
from rl_natural import p
from native22 import Proof
from paths22 import configure
from profile_long_data import HIVE
from profile_metrics import interval

OUT=JOB/"stage"


def stem(domain):
    return domain+"-native"
SPEC={"sample":(["A0","B0","A","B","C","D"],128,40),
      "det":(["legacy","camp","A","B","C","D"],64,24),
      "pilot":(["speed"],4,2)}


def event(seed,act,tier,index,domain):
    return int.from_bytes(sha256(f"rl2/stage/{domain}/{seed}/{act}/{tier}/{index}".encode()).digest()[:8],"big")


def stage(verifier,seed,record):
    if not record["resolved"]:
        return {}
    replay,=verifier.check([p.full(seed,ov_transcript=record["tape"])])
    transcript=replay["ov_transcript"]
    selected={}
    for row in transcript["outside"]:
        s=row["pre"]
        act=s["act"]
        if s["phase"]=="MapChoice" and s["floor"]=={1:8,2:22}[act] and act not in selected:
            tape=record["tape"][:row["step"]]
            # Collector and ACT2 replay both cast to u32. S validates that width before transport.
            hit,=verifier.check([p.full(seed%(2**32),outer_inspect=tape)])
            v=hit["outer_inspect"]
            src=v["source"]
            assert all(src[k]==s[k] for k in ("act","floor","hp","max","deck","relics","potions","gold","belt"))
            if src["monster_visits"]>=(2 if act==2 else 3):
                selected[act]=dict(tape=tape,src=src,pool=v["pool"])
    return selected


def build(domain):
    active()
    start=perf_counter()
    groups=SPEC[domain]
    labels=groups[0]
    panels={k:JOB/"panels"/(domain+"-"+k) for k in labels}
    seeds=read(panels[labels[0]]/"plan.json")["seeds"]
    assert all(read(f/"plan.json")["seeds"]==seeds for f in panels.values())
    configure(OUT/("inspect-"+stem(domain)))
    lab=Proof(open_pin(HIVE),False)
    cases=[]
    counts={1:0,2:0}
    inspected=0
    try:
        for seed in seeds:
            if all(counts[a]>=groups[a] for a in counts):
                break
            active()
            inspected+=1
            valid=[a for a in counts if counts[a]<groups[a]]
            eligible=defaultdict(dict)
            for k,f in panels.items():
                ref=read(f/f"{seed}.receipt.json")["file"]
                bundle=orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))
                assert bundle["seed"]==seed
                for a,state in stage(lab,seed,bundle["worlds"][0]).items():
                    eligible[a][k]=state
                valid=[a for a in valid if k in eligible[a]]
                if not valid:
                    break
            for a in valid:
                states=eligible[a]
                pools=[s["pool"] for s in states.values()]
                common={t:sorted(set.intersection(*(set(q[t]) for q in pools))) for t in ("normal","elite")}
                common["boss"]=sorted(set(q["boss"] for q in pools))
                if len(common["boss"])!=1 or any(not options for options in common.values()):
                    continue
                counts[a]+=1
                distinct=defaultdict(list)
                for k,v in states.items():
                    distinct[tuple(v["tape"])].append(k)
                for tape,owners in distinct.items():
                    src=states[owners[0]]["src"]
                    for tier,room,n in (("N","normal",6),("E","elite",3),("Boss","boss",3)):
                        pool=common[room]
                        for j in range(n):
                            encounter=pool[event(seed,a,tier,j,"enc")%len(pool)]
                            scenario=dict(encounter=encounter,mode="full",key=event(seed,a,tier,j,"world"))
                            cases.append(dict(id=len(cases),act=a,tier=tier,owners=owners,
                                origin=seed,menu=dict(seed=seed%(2**32),tape=list(tape[:-1])),
                                option=tape[-1],scenario=scenario,source=src))
    finally:
        lab.close()
    assert cases and len(cases)<=sum(groups[1:])*len(labels)*12
    template=read(tp8_run.ROOT/"capacity-mixed/panel.json.gz")
    base={k:template[k] for k in ("binary","proof","policy")}
    save(OUT/(stem(domain)+".json.gz"),dict(**base,cases=cases,matched=list(counts.values()),inspected=inspected,
                                        seconds=perf_counter()-start))
    print(domain,counts,len(cases),flush=True)


def launch(domain):
    active()
    name="stage-"+stem(domain)
    path=OUT/(stem(domain)+".json.gz")
    if not path.exists():
        build(domain)
    original=tp8_run.run_campaign
    original_read=tp8_run.read
    def load(p):
        return read(path) if p==tp8_run.ROOT/"stage-frozen/panel.json.gz" else original_read(p)
    def isolated(args,**kwargs):
        active()
        assert kwargs["extra_command"][-2]=="--study-panel"
        kwargs["extra_command"][-1]=str(path)
        kwargs.update(root=JOB/"queries",cap=2_500_000_000)
        original(args,**kwargs)
    tp8_run.read=load
    tp8_run.run_campaign=isolated
    sys.argv=[sys.argv[0],name,"o96","mechanism","--input","stage-frozen","--deadline",END.isoformat()]
    tp8_run.main()


def assess(domain):
    from tp8_validate import validate_policy
    plan=read(OUT/(stem(domain)+".json.gz"))
    folder=JOB/"queries"/("stage-"+stem(domain))
    data=defaultdict(dict)
    rows=[]
    for f in folder.glob("lane-*.jsonl"):
        for line in f.read_bytes().splitlines():
            log=orjson.loads(line)
            body=orjson.loads(gzip.decompress(open_pin(log["file"]).read_bytes()))
            case=plan["cases"][log["id"]]
            proof=body["proof"]
            assert proof["verified"] and not proof["invalid"] and case["scenario"]["key"]==proof["query"]["key"]
            assert case["source"]["max"]==proof["entry"]["entry_hp"]
            validate_policy(case,body,"o96")
            h=case["source"]["max"]
            y=proof["hp"] if proof["win"] else 0
            score=[h-y,(h-y)/h,int(not proof["win"])]
            key=(case["act"],case["tier"],case["menu"]["seed"],case["scenario"]["key"])
            for name in case["owners"]:
                assert name not in data[key]
                data[key][name]=score
            rows.append([log["id"],*score])
    assert sorted(r[0] for r in rows)==list(range(len(plan["cases"])))
    labels=SPEC[domain][0]
    assert all(set(k)==set(labels) for k in data.values())
    report={}
    for a in [1,2]:
        for tier in ["N","E","Boss"]:
            groups=defaultdict(list)
            for (act,t,seed,key),items in data.items():
                if act==a and t==tier:
                    groups[seed].append([items[k] for k in labels])
            if not groups:
                continue
            per_seed=np.array([np.mean(group,0) for group in groups.values()])
            pairs=[(0,1),(2,3),(3,4),(4,5),(0,2),(1,3),(1,4),(1,5)]
            report[f"{a}/{tier}"]=dict(n=len(groups),means=dict(zip(labels,per_seed.mean(0).tolist())),
                delta={labels[j]+"~"+labels[i]:interval(per_seed[:,j]-per_seed[:,i]) for i,j in pairs if j<len(labels)})
    save(OUT/(domain+"-results.json"),dict(plan=pin(OUT/(stem(domain)+".json.gz")),coverage=plan["matched"],
             inspected=plan["inspected"],physical=len(rows),conditions=len(data),results=report))


if __name__=="__main__":
    domain=sys.argv[1]
    if "--assess" not in sys.argv:
        try:
            launch(domain)
        except SystemExit as stop:
            if stop.code:
                raise
    assess(domain)
