"""Additional predeclared paired full starts using exactly the four locked confirmation models."""
from collections import Counter
from night_inputs import *
from panels import one
from ledger import intervals

def execute():
    design=read(OUT/"full-replication.json");lock=read(LOG/"confirm-lock.json")
    low,high=design["worlds"];tags=design["models"]
    assert high-low+1==design["waves"]*design["per_wave"]
    assert list(lock["candidates"])==tags
    for c in [CFG["training_worlds"],CFG["development_full"],CFG["development_donors"],lock["full"],lock["donor"]]:assert c[1]<low or c[0]>high
    folder=LOG/"full-replication";folder.mkdir(exist_ok=True)
    pin={k:assets.verify(lock["candidates"][k]).parent for k in tags}
    plan=dict(design=assets.sha(OUT/"full-replication.json"),candidates=lock["candidates"],native=assets.entry(EXE),outside=assets.entry(OUTSIDE/"capacity.bin"))
    if (folder/"lock.json").is_file():assert read(folder/"lock.json")==plan
    else:save(folder/"lock.json",plan)
    totals={k:[] for k in tags};began=time.time()
    for wave in range(design["waves"]):
        if time.time()>deadline("deadline")-240:break
        seeds=list(range(low+wave*design["per_wave"],low+(wave+1)*design["per_wave"]))
        for tag in tags:
            shard=folder/f"{wave:02}-{tag}.json.gz"
            if not shard.exists():
                data=[]
                with workers(pin[tag]) as w:
                    for i in range(0,len(seeds),32):
                        jobs=[full(s) for s in seeds[i:i+32]]
                        batch=rows(w,jobs)
                        assert all(not r["interventions"] for r in batch)
                        data.extend(map(one,batch))
                assert [r["seed"] for r in data]==seeds
                save(shard,data)
            data=zipped(shard)
            assert [r["seed"] for r in data]==seeds
            for win in data:
                if win["status"]!="Victory":continue
                out=LOG/"victories"/f"replication-{tag}-{win['seed']}.json.gz"
                if out.exists():continue
                with workers(pin[tag],1) as replay:
                    record=rows(replay,[full(win["seed"],record_roots=True)])[0]
                assert record["status"]=="Victory" and not record["interventions"] and record["tape"]==win["tape"] and record["actions_hash"]==win["actions_hash"]
                save(out,dict(policy=lock["candidates"][tag],native=assets.entry(EXE),outside=assets.entry(OUTSIDE/"capacity.bin"),
                     protocol=full(win["seed"]),original=win,independent=record))
            totals[tag].extend(data)
        print("wave",wave+1,len(totals[tags[0]]),time.time()-began,flush=True)
    summary={};paired={}
    for tag,g in totals.items():
        n=len(g);assert n==len(totals[tags[0]])
        summary[tag]=dict(n=n,status=Counter(r["status"] for r in g),wins=sum(r["status"]=="Victory" for r in g),mean_floor=sum(r["floor"] for r in g)/n if n else None,
                          max_floor=max((r["floor"] for r in g),default=None),boss_seen=[sum(i in r["boss"] for r in g) for i in range(1,5)],
                          boss_pass=[sum(i in r["pass"] for r in g) for i in range(1,5)])
        if n and tag!="9c1-best":paired[tag]=intervals([r["floor"] for r in g],[r["floor"] for r in totals["9c1-best"]])
    save(folder/"result.json",dict(seconds=time.time()-began,planned=high-low+1,policies=summary,paired_floor_vs_9c1=paired))
if __name__=="__main__":execute()
