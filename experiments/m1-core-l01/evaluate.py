"""Validate on development data before freezing both held-out run lists and deploying w18."""
import gzip
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
CORE=HERE.parents[1]
E=HERE/"evidence"
W=CORE/"logs/core-l01"
WEIGHTS=HERE.parent/"m1-core-l0/w18.f32"
PIN="9bc8526b94763fcbedbcddc8d3b94ab5748a1935572404d9762cc00c1ff9eea0"
PANELS={"6b2":"f923f6ffd00a3bf6795794f21696a655053d2a6cbc3908e2dafe72d33d6eccb8",
        "6a":"092cd81dea8f7ad39b5997b4e7d9e2cb91c6d3bc81e94985d5fa5421a523093a"}
ARMS={"6b2":["v2","low","general"],"6a":["v2","low","g2","clone"]}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())
def dump(name,obj):
    (E/name).write_text(json.dumps(obj,indent=1,allow_nan=False),encoding="utf8")
def gzwrite(name,obj):
    with gzip.open(E/name,"wt",encoding="utf8") as f:json.dump(obj,f,separators=(",",":"),allow_nan=False)
def hist(panel):
    return HERE.parent/("m1-core"+panel)/"evidence"
def produce(exe,tag,jobs,offset=0,ntrace=2,fixture=False):
    path=W/(tag+".json")
    path.write_text(json.dumps(jobs))
    t=time.perf_counter()
    p=subprocess.run([exe,WEIGHTS,path,str(offset),str(ntrace),"fixture" if fixture else "off"],capture_output=True,check=True,timeout=120)
    rows=list(map(json.loads,p.stdout.splitlines()))
    assert [(r["family"],r["seed"]) for r in rows]==[(x["family"],x["spec"]["seed"]) for x in jobs]
    return rows,dict(wall=time.perf_counter()-t,stderr=p.stderr.decode(errors="replace")[:2000])

def development(exe):
    import numpy as np
    import torch
    sys.path.insert(0,str(CORE/"engine/CoreL0"))
    from train import Network
    jobs=read(HERE.parent/"m1-core5g/evidence/dev-battles.json")[:12]
    base,receipt=produce(exe,"dev",jobs,ntrace=12,fixture=True)
    assert all(r["terminal"] for r in base)
    f=base[0]["fixture"]
    model=Network()
    weights=np.fromfile(WEIGHTS,dtype="<f4")
    t=0
    with torch.no_grad():
        for p in model.parameters():
            p.copy_(torch.from_numpy(weights[t:t+p.numel()]).reshape(p.shape));t+=p.numel()
        assert t==len(weights)
        logits,val=model([(np.array(f["rows"],np.float32),f["state_len"],np.array(f["links"]))])
    err=max(np.max(np.abs(logits.detach().numpy()[0]-f["logits"])),abs(val.item()-f["value"]))
    assert err<3e-5
    def h(s):
        n=2166136261
        for b in s.encode():n=((n^b)*16777619)&0xffffffff
        return n%2048
    menu=base[0]["trace"][0]["menu"]
    board=base[0]["trace"][0]["board"]
    binds=0
    for a,links in zip(menu,f["links"],strict=True):
        if a.startswith("PlayCard"):
            i=int(re.search(r"hand_index: (\d+)",a)[1])
            assert links[1]==2+i and f["rows"][links[1]][0]==h(board["hand"][i]["kind"])
            target=re.search(r"target: Some\((\d+)\)",a)
            if target:
                enemy=board["enemies"][int(target[1])]
                assert f["rows"][links[2]][0]==h(enemy["kind"])
                assert abs(f["rows"][links[2]][15]-min(8,enemy["hp"]/40))<1e-5
            binds+=1
    costs=[receipt];sens={}
    for shift in [-7,7]:
        alt,cost=produce(exe,"dev"+str(shift),jobs,shift,12)
        costs.append(cost)
        sens[shift]=dict(first_changed=sum(a["trace"][0]["index"]!=b["trace"][0]["index"] for a,b in zip(alt,base)),
                         outcome_changed=sum(a["status"]!=b["status"] for a,b in zip(alt,base)),
                         hp_changed=sum(a["end"]!=b["end"] for a,b in zip(alt,base)))
    # Compare public facts on independently constructed development openings only.
    olddir=CORE/"logs/core6a/cal-v2-0"
    records=list(map(json.loads,gzip.open(olddir/"public.gz")))[:len(base)]
    raw=[st["observation"]["facts"] for r in records for st in r["segment"]["steps"]]
    normalized=lambda s:re.sub("[^a-z0-9]","",s.lower())
    match=Counter()
    for j,r,o in zip(jobs,base,records,strict=True):
        s=j["spec"];b=r["trace"][0]["board"]; facts=o["segment"]["steps"][0]["observation"]["facts"]
        assert s["seed"]==o["seed"] and (b["hp"],b["max_hp"])==(s["hp"],s["max_hp"])
        deck=lambda xs:Counter((normalized(i),u) for i,u in xs)
        canonical={kind:entry for entry,u,kind in r["deck"]}
        assert [(entry,u) for entry,u,_ in r["deck"]]==[(c["id"],c["upgrade"]) for c in s["deck"]]
        assert deck((entry,u) for entry,u,_ in r["deck"])==deck((c["id"],c["upgrade"]) for c in s["deck"])
        for field in ["hp","max_hp","block","energy","stars","gold","turn","round"]:
            match[field]+=b[field]==facts[field]
        match["hand_ids_and_levels"] += [(normalized(canonical.get(c["kind"],c["kind"])),c["level"]) for c in b["hand"]]==[(normalized(c["id"]),c["upgrade"]) for c in facts["hand"]]
        match["enemy_hp_vector"] += [e["hp"] for e in b["enemies"]]==[e["hp"] for e in facts["enemies"]]
    gaps={k:sum(k not in x for x in raw) for k in ["max_energy","play","relics"]}
    cards=[c for x in raw for c in x["hand"]]
    evidence=dict(jobs=len(base),forward_max_abs=float(err),play_bindings=binds,menu_size=len(menu),outcomes=Counter(r["status"] for r in base),floor_sensitivity=sens,
                  public_steps=len(raw),missing_board_fields=gaps,nonempty_bag_steps=sum(bool(x["belief"]["counts"]) for x in raw),hand_instances=len(cards),
                  missing_card_fields={k:sum(k not in c for c in cards) for k in ["tags","keywords","replay","base_cost","card_type"]},opening_matches=match,
                  example={"rust_card":board["hand"][0],"h5_card":raw[0]["hand"][0],"rust_enemy":board["enemies"][0],"h5_enemy":raw[0]["enemies"][0]},receipts=costs)
    dump("development.json",evidence)
    gzwrite("dev-witness.gz",base[0])
def verify_panels():
    info={}
    for panel,pin in PANELS.items():
        d=hist(panel); p=d/"confirm.gz"; jobs=json.load(gzip.open(p))
        assert sha(p)==pin==read(d/"selection.json")["panel_sha"]
        keys=[(x["family"],x["spec"]["seed"]) for x in jobs]
        assert set(Counter(x for x,_ in keys).values())=={2} and len(set(keys))==len(keys)
        info[panel]={}
        for arm in ARMS[panel]:
            paths=sorted(d.glob(f"confirm-{arm}-*.json"));parts=[read(p) for p in paths]
            rows=[r for part in parts for r in part["rows"]]
            assert keys==[(r["family"],r["seed"]) for r in rows]
            ids={part["policy"]["id"] for part in parts}
            assert len(ids)==1
            if panel=="6b2":
                assert ids=={read(d/"selection.json")["policies"][arm]}
                assert all(sha(p)==read(d/"manifest.json")[p.name] for p in paths)
            info[panel][arm]=dict(policy=ids.pop(),wins=sum(r["status"]=="Victory" for r in rows),terminal=sum(r["end"] is not None for r in rows),receipts={p.name:sha(p) for p in paths})
    assert [(info["6b2"][a]["wins"],info["6b2"][a]["terminal"]) for a in ARMS["6b2"]]==[(169,356),(173,358),(170,357)]
    return info
def main():
    exe=Path(sys.argv[1]).resolve()
    E.mkdir(exist_ok=True);W.mkdir(exist_ok=True,parents=True)
    assert sha(WEIGHTS)==PIN
    old=verify_panels()
    development(exe)
    freeze=dict(weights=PIN,panels=PANELS,history=old,protocol=sha(HERE/"protocol.md"),binary=sha(exe),source=sha(HERE/"synthetic.rs"),greedy="first maximum")
    dump("freeze.json",freeze)
    for panel in PANELS:
        jobs=json.load(gzip.open(hist(panel)/"confirm.gz"))
        rows,timing=produce(exe,panel,jobs)
        traces=[]
        for row in rows:
            if row.get("trace"):traces.append(dict(seed=row["seed"],trace=row["trace"]))
            for k in ["trace","fixture"]:row.pop(k,None)
        gzwrite(panel+"-rows.gz",rows);gzwrite(panel+"-traces.gz",traces);dump(panel+"-time.json",timing)
if __name__=="__main__":main()
