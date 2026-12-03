"""Read repaired and legacy step rewards from actual binary samples at sealed 9B controls."""
from night_inputs import *
from night_learner import base,prior,production,rewards,np

def main():
    ix=read(REPO/"experiments/m1-rep-9a/assets.json")["archived"]
    roots={r["id"]:r for r in zipped(assets.verify(ix["roots"]))}
    labels={}
    for r in zipped(assets.verify(ix["natural"])):
        if r["enc"] not in ("TEST_SUBJECT_BOSS","WATERFALL_GIANT_BOSS"):continue
        bar=tuple(m for k,h,m in r["trace"][-1][1] if k in ("TestSubject","WaterfallGiant"))
        labels.setdefault((r["enc"],r["status"],bar),r)
    controls=[(roots[r["id"]],r["rng"],r["actions_hash"]) for r in labels.values()]
    fresh=zipped(next(iter(sorted((LOG/"supply/development_donors").glob("*.gz")))))["roots"]
    controls.extend((r,r["seed"],None) for r in fresh if r["boss"]==0 and r["act"]==1)
    db,_,_,_=base.boot("B2");mask=np.array([r[1] for r in db["rows"]])
    out=[]
    with workers(assets.verify(INDEX["initial"]["weights"]).parent,6) as w:
        for version in ("rep7b-v1",CFG["reward"]):
            jobs=[fight(r,sample=True,eval=False,observed=True,rng=s,reward_version=version) for r,s,_ in controls]
            episodes,shards=production.run_jobs(w,jobs);i=0;items=[]
            for shard in shards:
                reader=prior.Reader(shard/"rollout.bin")
                for r in read(shard/"episodes.json"):
                    root,_,expected_hash=controls[i];i+=1
                    assert r["valid"] and r["reward_version"]==version
                    if expected_hash:assert r["actions_hash"]==expected_hash
                    ep=[reader.frame(mask) for _ in range(r["steps"])]
                    steps=[x[7] for x in ep];production.credit(ep,r)
                    assert all(x==0 for x in steps[:-1]) and abs(steps[-1]-r["reward"])<1e-7
                    if version==CFG["reward"]:assert abs(steps[-1]-rewards(r,root["enc"],root["boss"]))<3e-6
                    items.append(dict(root=root["id"],enc=root["enc"],boss=root["boss"],status=r["status"],version=version,
                                      steps=len(ep),reward=steps[-1],hash=r["actions_hash"],last=r["trace"][-1]))
                assert reader.pos==len(reader.data)
            out.append(items)
        for a,b in zip(*out,strict=True):
            assert a["hash"]==b["hash"]
            if not a["boss"] or a["status"]=="BattleVictory":assert a["reward"]==b["reward"]
        hidden=rows(w,[fight(r,hidden_test=True) for r in fresh[:8]])
        assert all(r["hidden_test"] for r in hidden)
    save(LOG/"reward-proof.json",dict(cases=out,hidden_checks=len(hidden),native=assets.entry(EXE)))
if __name__=="__main__":main()
