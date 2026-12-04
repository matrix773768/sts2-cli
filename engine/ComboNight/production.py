"""Append-only policy-identified natural battle and turn-label shards. Commit receipt written last."""
from labels import labels
from study import *
from collections import Counter
def gate():
    z=load(OUT/"costs-metrics.json");pr=load(OUT/"privacy-P.json");audit=load(OUT/"producer-gate-replay.json")
    proof=load(OUT/"historical-fight-binding.json")
    assert all(not s["duplicate_floors"] for s in proof.values())
    assert pr["counts"]["rng"]>=400 and pr["counts"]["order"]>0 and audit["counts"]["unique_replays"]>500
    pairs=z["pairs"];g=pairs["M-A"]["all"];bo=pairs["M-B"]["all"]
    severe=g["hp"]["ci95"][1]<-1 or g["win"]["ci95"][1]<-.015 or bo["hp"]["ci95"][1]<-2.5
    # Exploratory release performed by the actual producer is also checked against the naturally restored greedy entry.
    src={(j["seed"],len(j["prefix"])):f for j,f in roots("gate",64)};world=[];diff=[];dw=[]
    for p in sorted((LOG/"producer-gate"/"P").glob("*.gz")):
        for r in load(p)["rows"]:
            f=src[r["world"],r["entry_step"]];world.append(r["world"]);diff.append(r["hp"]-f["hp"]);dw.append(int(r["win"])-int(f["win"]))
    from statistics_value import clustered
    trial=clustered(world,diff);wins=clustered(world,dw);severe|=trial["ci95"][1]<-1 or wins["ci95"][1]<-.015
    choose="B" if severe else "P";cfg=read(OUT/"policies"/(choose+".json"))
    modules=[HERE/"organizer.py",HERE/"actor_net.py",HERE/"wire.py",HERE/"combo.rs",HERE/"combo_dispatch.rs",HERE.parent/"CombatValue/encode.py",HERE.parent/"CombatValue/train.py",HERE.parent/"CombatValue/panel.py"]
    contract=dict(source_hashes={p.relative_to(REPO).as_posix():sha(p) for p in modules},policy=choose,config=cfg,collector=assets.entry(binary("collect-v2")),sample=trial,win=wins,severe=bool(severe),gate_epoch=time.time(),no_assist=True,worlds=SPLITS)
    path=OUT/"g1-producer.json"
    if path.exists():assert read(path)["config"]==cfg
    else:write(path,contract)
def generate(gen,split,startidx,stopidx,lanes,lane,pilot=False):
    conf=read(OUT/(gen+"-producer.json")) if not pilot else dict(policy="P",config=read(OUT/"policies/P.json"),collector=assets.entry(binary("collect-v2")))
    pol=Policy(conf["policy"]);assert pol.conf==conf["config"]
    assert all(sha(REPO/p)==h for p,h in conf.get("source_hashes",{}).items())
    # Same frozen search implementation; this build additionally records instance labels and post-battle resources.
    pol.exe=assets.verify(conf["collector"]);outer=native.scorer()
    base,maxn=SPLITS[gen+"-"+split] if not pilot else (4280800000,32)
    assert startidx%4==0 and stopidx<=maxn
    namespace=gen if not pilot else "pilot";stats=Counter()
    actor=DATA/(namespace+"-actor")/split;worlds=DATA/namespace/split;menus=LOG/(namespace+"-menus")/split;index=DATA/(namespace+"-index")/split
    for idx in range(startidx+lane*4,stopidx,lanes*4):
        first=base+idx;receipt=index/f"{first}.json";name=f"{first}.json.gz"
        if receipt.exists():
            rec=load(receipt);assert rec["policy_sha"]==sha(OUT/"policies"/(pol.key+".json"));continue
        begin=time.time();js=[full(seed,infer=True,extended=True,night_labels=True) for seed in range(first,min(base+stopidx,first+4))]
        raw=pol.sim(js,outer=outer);labels_in=[];log=[];trajectory=[];ct=Counter()
        for w in raw:
            valid={a[0]:f["entry_step"] for f in w["settled"] for a in f["actions"]}
            obs=[r for r in w["night_obs"] if r[0] in valid];assert len(obs)==len(valid)
            # Segment supervisable turns by physical battle entrance even for consecutive combats on one floor.
            labels_in.append(dict(world=w["world"],obs=obs,entries=valid))
            states,ms=pack_menus(w);log.append(dict(world=w["world"],states=states,menus=ms))
            ct.update(worlds=1,fights=len(w["settled"]),C=sum(len(f["cs"]) for f in w["settled"]),decisions=len(obs),unresolved_decisions=len(w["night_obs"])-len(obs),
                      queries=len(ms),candidates=sum(m["count"] for m in ms),transitions=sum(m["stats"]["steps"] for m in ms))
            assert all(m["stats"].get("invalid",0)==0 for m in ms)
            trajectory.append(native.compact(w))
        pack=labels(labels_in);pack.update(fights=ct["fights"],continuation=pol.key,source=name)
        for path,obj in ((worlds/name,trajectory),(actor/name,pack),(menus/name,log)):dump(path,obj)
        dump(receipt,dict(first=first,split=split,generation=gen,policy=pol.key,policy_sha=sha(OUT/"policies"/(pol.key+".json")),counts=ct,seconds=time.time()-begin,
            files=[assets.entry(p/name) for p in (worlds,actor,menus)]))
        stats.update(ct)
        if ((idx-startidx)//(4*lanes))%8==0:print(gen,split,lane,idx,stats["fights"],flush=True)
def run(gen,split,start,stop,lanes,pilot):
    procs=[subprocess.Popen([sys.executable,"-X","utf8",__file__,"lane",gen,split,str(start),str(stop),str(lanes),str(i),str(int(pilot))]) for i in range(lanes)]
    try:
        while any(p.poll() is None for p in procs):
            if any(p.poll() not in (None,0) for p in procs):raise RuntimeError("production lane failed; completed receipts retained")
            time.sleep(2)
        assert all(p.returncode==0 for p in procs)
    finally:
        for p in procs:
            if p.poll() is None:p.terminate()
            p.wait()
if __name__=="__main__":
    if sys.argv[1]=="gate":gate()
    elif sys.argv[1]=="lane":generate(sys.argv[2],sys.argv[3],*map(int,sys.argv[4:]))
    else:run(sys.argv[2],sys.argv[3],*map(int,sys.argv[4:7]),sys.argv[1]=="pilot")
