"""Lock the candidates, then collect independent worlds and replay each natural full victory."""
import argparse
from night_inputs import *
from panels import evaluate
from supply import generate

def main(baseline_only=False):
    from final_contract import apply_reservation
    apply_reservation()
    choices={"latest8213":assets.verify(INDEX["initial"]["weights"]).parent,
             "9c1-best":assets.verify(INDEX["best"]["files"]["weights"]).parent}
    if not baseline_only:
        seal=read(LOG/"sealed.json")
        choices.update({"selected-full-best":MODEL/"full-best","10a-latest":assets.verify(seal["export"]).parent})
        assert assets.sha(choices["selected-full-best"]/"capacity.bin")==seal["bests"]["full"]["weights"]
    lock=dict(candidates={k:assets.entry(d/"capacity.bin") for k,d in choices.items()},full=CFG["confirmation_full"],
              donor=CFG["confirmation_donors"],contract=assets.sha(OUT/"contract.json"),sealed_at=time.time())
    path=LOG/"confirm-lock.json"
    if path.exists():
        prior=read(path);assert prior["candidates"]==lock["candidates"]
    else:save(path,lock)
    low,high=CFG["confirmation_donors"]
    with workers(choices["9c1-best"]) as w:
        for s in range(low,high+1,32):
            if time.time()>deadline("deadline")-120:raise TimeoutError("confirmation reserve")
            if not (LOG/"supply/confirmation_donors"/f"{s}.json.gz").exists():generate(w,"confirmation_donors",s,32,lock["candidates"]["9c1-best"]["sha256"])
    from verify_victories import verify
    for source in ("development_donors","confirmation_donors"):
        for path in sorted((LOG/"supply"/source).glob("*.gz")):
            donor=zipped(path)
            for world in donor["worlds"]:
                if world["status"]=="Victory" and not world["assist"]:
                    verify(world,donor["policy"],source,sample=world["sample"])
    for name,folder in choices.items():
        dest=LOG/"final"/f"{name}.json.gz"
        if not dest.exists():
            with workers(folder) as w:evaluate(w,"final",name,lock["candidates"][name]["sha256"])
        wins=[r for r in zipped(dest)["episodes"]["full"] if r["status"]=="Victory"]
        if wins:
            with workers(folder,2) as w:
                for win in wins:
                    replay=rows(w,[full(win["seed"],record_roots=True)])[0]
                    assert replay["status"]=="Victory" and replay["tape"]==win["tape"] and replay["actions_hash"]==win["actions_hash"]
                    assert not replay["interventions"] and not win["interventions"]
                    save(LOG/"victories"/f"{name}-{win['seed']}.json.gz",dict(policy=lock["candidates"][name],native=assets.entry(EXE),
                         outside=assets.entry(OUTSIDE/"capacity.bin"),protocol=full(win["seed"]),original=win,independent=replay))
        print(name,zipped(dest)["result"]["rank"],flush=True)
    if not baseline_only and (OUT/"full-replication.json").exists():
        from full_replication import execute
        execute()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--baseline-only",action="store_true");main(p.parse_args().baseline_only)
