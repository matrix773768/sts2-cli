"""Seal the frozen contracts, full simulation index, paired checks and wall ledger."""
from collections import Counter
from datetime import datetime
import hashlib
from amplitude import *
from select_amp import read_groups
from direction_amp import dominance_interval
from candidates import seed_for
from survey_panels import exclusions

def main(start):
    # Strict inequalities may bound both sides. A tie does not beat another candidate.
    assert dominance_interval([0.,1.,-3.],[1.,0.,2.],0,[1,2])==dict(infimum=1.,upper=3.,at_zero=False)
    assert dominance_interval([0.,1.],[0.,1.],0,[1]) is None
    assert dominance_interval([0.,0.],[1.,1.],0,[1]) is None
    assert dominance_interval([1.,0.],[0.,1.],0,[1])==dict(infimum=0.,upper=1.,at_zero=True)
    ids=js(RESULT/"identity.json");assert ids["all_equal"]
    lock=js(RESULT/"selection.json");assert lock["design_sha256"]==assets.sha(RESULT/"design.json")
    refs=js(OLD_RESULT/"ledger.json")["protected_verified"]+[assets.entry(BASE),assets.entry(PREV/"dev.json.gz")]
    previous=js(OLD_RESULT/"ledger.json")["native"];assets.verify(previous);assert assets.verify(previous)==BASE
    old=assets.resolve("experiment-logs/rep9d0-hp-v2")
    prev_ledger=js(REPO/"experiments/m1-rep-9d0/ledger.json")
    selected={str((old/f).relative_to(assets.ROOT).as_posix()) for f in ("train.json.gz","validation-certified.json.gz","input-index.json")}
    for item in prev_ledger["artifacts"]:
        if item["path"] in selected:refs.append(item)
    for ref in refs:assets.verify(ref)
    specs={p:{s["world"]:s for s in gz(OUT/(p+".json.gz"))} for p in ("dev","confirm")}
    assert not set(specs["dev"])&set(specs["confirm"])
    assert not {r["family"] for r in specs["dev"].values()}&{r["family"] for r in specs["confirm"].values()}
    prior_worlds=exclusions()|set(js(PREV/"screen.json")["donors"])
    assert not set(specs["confirm"])&prior_worlds
    asset_index={};timing={};counts={};quality=Counter()
    for p in ("dev","greedy","stream-dev","confirm","stream-confirm"):
        paths=sorted((OUT/p).glob("*.gz"));by=Counter();total=0;worlds=set();raw=[]
        for file in paths:
            data=gz(file);by.update(data["timing"])
            if "confirm" in p:assert file.stat().st_mtime>=lock["frozen_unix"]
            for g in data["groups"]:
                world=g["world"];assert world not in worlds;worlds.add(world)
                s=specs["confirm" if "confirm" in p else "dev"][world]
                if s["kind"]=="C":assert s["public"]==s["job"]["restore_c"]["state"]["board"]
                original=fingerprint(s["public"]);total+=len(g["attempts"])
                for r in g["attempts"]:
                    assert r["rng"]==seed_for(s,0 if p.startswith("stream") else r["rep"])
                    assert r["start"]==original and r["goal"]==(None if r["arm"] in ("A","B","H") else GRID[r["rep"]])
                    if s["kind"]=="C":
                        assert r["commit"]["goal"]==r["goal"];quality["pre_draw_callbacks"]+=1
                    quality["decision_rows"]+=r["steps"]
            raw.append(dict(**assets.entry(file),worlds=[g["world"] for g in data["groups"]]))
        asset_index[p]=raw;timing[p]=by;counts[p]=dict(worlds=len(worlds),trials=total)
        if p in specs:assert set(specs[p])==worlds
        assert len(gz(OUT/(p+"-per-root.json.gz")))==len(worlds)
    extras=[assets.entry(p) for p in sorted(OUT.glob("*.gz"))]+[assets.entry(OUT/"screen.json")]
    for name in ("design","selection"):
        src=RESULT/(name+".json");dst=OUT/(name+"-locked.json")
        if not dst.exists():shutil.copyfile(src,dst)
        assert src.read_bytes()==dst.read_bytes();extras.append(assets.entry(dst))
    save(RESULT/"asset-index.json",dict(assets="STS2_ASSET_ROOT",shards=asset_index,extras=extras))
    t=datetime.fromisoformat(start);end=datetime.now(t.tzinfo);duration=(end-t).total_seconds();assert 0<duration<1800
    save(RESULT/"ledger.json",dict(started=start,sealed=end.isoformat(),seconds=duration,budget=1800,parent="ea233694b9a36c551f64ccfca3802ff924e54256",
        protected_inputs=refs,diagnostic_native=assets.entry(EXE),native_candidate_studies=counts,arm_batch_seconds=timing,
        supplemental_entropy_trials=js(RESULT/"entropy-onpolicy.json")["attempts"],identity_and_score_audit=ids,
        extra_audit_jobs=dict(old_vs_new_dynamic_and_constant_zero=576,unpacked_all_output_jobs=24,native_witness_queries=64),
        native_screen_donors=len(js(OUT/"screen.json")["donors"]),native_screen_tested=js(OUT/"screen.json")["attempted"],
        world_overlap=0,family_overlap=0,gradient_updates=0,validation=quality,
        note="Elapsed wall includes build, screening, developer evaluation, confirmation, supplemental checks and archiving. Worker pool and extraction clocks overlap across concurrent studies. Reused anchor A in subset statistics adds no simulations."))
if __name__=="__main__":main(sys.argv[1])
