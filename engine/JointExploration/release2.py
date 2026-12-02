"""Validate every trial and seal per-root evidence, timing and frozen asset identities."""
import argparse
import hashlib
from datetime import datetime
from collections import Counter
from joint import *
from goals2 import grid,scale,draw_count
from candidates import seed_for

def main(started):
    start=datetime.fromisoformat(started);assert start.tzinfo is not None
    lock=js(RESULT/"grid-lock.json");mix=js(RESULT/"mix-lock.json")
    assert assets.sha(RESULT/"grid-lock.json")==mix["grid_contract_sha256"]
    immutable=js(PREVIOUS/"ledger.json")
    refs=immutable["inputs_verified"]+[immutable["executables"][0]]
    for ref in refs:assets.verify(ref)
    from reader import sha256
    consulted=js(PREVIOUS/"learning-index.json")["shards"]
    previous_shards=[e["data"] for e in consulted if e["source"] in ("historical","natural")]
    for e in previous_shards:
        p=OLD/e["path"];assert sha256(p)==e["sha256"] and p.stat().st_size==e["bytes"]
    excluded=exclusions()
    current={};families={};counts=Counter();extras=[];indices={};quality={}
    for p in ("dev","confirm"):
        specs={s["world"]:s for s in gz(OUT/(p+".json.gz"))}
        current[p]=set(specs);families[p]={s["family"] for s in specs.values()}
        assert len(families[p])==len(specs) and not set(specs)&excluded
        raw=[];found=set();counts[p+"_root_types"]=dict(Counter(s["kind"] for s in specs.values()))
        ids=set();q=Counter()
        for file in sorted((OUT/p).glob("*.gz")):
            b=gz(file)
            if p=="confirm":assert file.stat().st_mtime>=mix["frozen_unix"]
            trials=0
            for g in b["groups"]:
                w=g["world"];s=specs[w];assert w not in found;found.add(w)
                public=s["public"];zc=scale(public,draw_count(s));wanted=grid(zc,lock["rule"])
                assert g["adaptive"]==wanted and g["scale"]==zc
                if s["kind"]=="C":assert public==s["job"]["restore_c"]["state"]["board"]
                # Additional future annotations are outside the pure public scale interface.
                assert grid(scale(dict(public,hidden_order=["invalid"],future_hand=[],terminal_outcome=True),draw_count(s)),lock["rule"])==wanted
                rr=g["attempts"];assert Counter(r["arm"] for r in rr)=={"A":1,**{t:9 for t in "BCDEFG"}}
                for r in rr:
                    t=r["arm"];rep=r["rep"];i=(w,t,rep);assert i not in ids;ids.add(i);trials+=1
                    d=(wanted if t in "EF" else GRID)[rep] if t not in "AB" else None
                    assert r["goal"]==d and r["start"]==fingerprint(public)
                    assert r["rng"]==(seed_for(s,rep) if t in "BDFG" else None)
                    if s["kind"]=="C":
                        assert r["commit"]["goal"]==d and r["commit"]["cut"]==s["job"]["restore_c"]["ordinal"]
                        q["pre_draw_locks"]+=1
                    else:assert r["commit"] is None
                    offset=int(s["kind"]=="C");effects=r["events"]
                    assert len(effects)==len(r["path"])+offset
                    a=l=0
                    for j,(da,dl,_) in enumerate(effects):
                        if j>=offset:
                            rem=r["path"][j-offset][4]
                            assert rem==([max(0,d[0]-a),d[1]-l] if d is not None else None)
                            q["audited_decisions"]+=1
                        a+=da;l+=dl
                    assert (a,l)==(r["damage"],r["loss"])
                    assert r["strict"]==(r["alive"] and a>=d[0] and l<=d[1] if d is not None else None)
            raw.append(dict(**assets.entry(file),worlds=[g["world"] for g in b["groups"]],trials=trials))
        assert found==set(specs)
        counts[p+"_attempts"]=len(ids)
        indices[p]=raw;quality[p]=dict(q)
        for f in (OUT/(p+".json.gz"),OUT/(p+"-per-root.json.gz")):extras.append(assets.entry(f))
    assert not current["dev"]&current["confirm"] and not families["dev"]&families["confirm"]
    assert not set(lock["calibration_worlds"])&(current["confirm"]|current["dev"])
    earlier={s["world"] for k in ("natural","historical","plain-roots") for s in gz(OLD/(k+".json.gz"))}
    assert not current["confirm"]&earlier
    assert len(current["confirm"])==TARGET and js(RESULT/"dev-stats.json")["verified_9d1"]==128*19
    supplement=js(RESULT/"shared-stream.json")
    assert supplement["matched_main"]==192 and supplement["attempts"]==1728
    extras.extend(assets.entry(OUT/f) for f in ("screen.json","shared-stream.json.gz"))
    lock_dir=OUT/"locks";lock_dir.mkdir(exist_ok=True)
    contracts={}
    for filename in ("grid-lock.json","mix-lock.json","stream-lock.json"):
        p=RESULT/filename
        target=lock_dir/filename
        if not target.exists():shutil.copyfile(p,target)
        assert target.read_bytes()==p.read_bytes()
        extras.append(assets.entry(target))
        contracts[filename]=hashlib.sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()
    save(RESULT/"asset-index.json",dict(root_env="STS2_ASSET_ROOT",shards=indices,additional=extras))
    close=datetime.now(start.tzinfo)
    elapsed=(close-start).total_seconds()
    assert 0<=elapsed<1800
    bounds={}
    for p in ("dev","confirm"):
        pp=OUT/p;files=list(pp.glob("*.gz"))
        bounds[p]=dict(first_shard=datetime.fromtimestamp(min(x.stat().st_mtime for x in files),start.tzinfo).isoformat(),
                       last_shard=datetime.fromtimestamp(max(x.stat().st_mtime for x in files),start.tzinfo).isoformat())
    save(RESULT/"ledger.json",dict(started=started,sealed=close.isoformat(),seconds_to_seal=elapsed,budget_seconds=1800,
        freeze=lock["freeze"],native=assets.entry(EXE),protected_verified=refs,read_only_9d1_shards_verified=len(previous_shards),
        contract_sha256_lf=contracts,
        counts=dict(counts),calibration_worlds=len(lock["calibration_worlds"]),donors=len(js(OUT/"screen.json")["donors"]),
        native_reference_screen=js(OUT/"screen.json")["attempted"],prior_ABC_exact_replays=2432,qa=quality,
        native_main_and_dev=counts["dev_attempts"]+counts["confirm_attempts"],shared_stream_extra=supplement["attempts"],
        gradient_updates=0,common_world_overlap=0,dev_confirm_family_overlap=0,screen_and_execution_notes="All screening, failed first screening setup, tuning, evaluation, QA and publishing count toward wall. Native decisions and outcomes verified throughout.",
        timing_by_arm={p:js(RESULT/(p+"-stats.json"))["timing"] for p in ("dev","confirm")},batch_windows=bounds,
        shared_stream_wall=supplement["wall"],workers_per_pool=8,throughput="Per-arm batch wall includes native IPC and decoded effect/route extraction. Shared compression and screening are outside per-arm times. Mixture reuses nine distinct slots.",
        measured_fronts=["ABC","ABCDEF","ABCDEFG"],asset_index="asset-index.json"))
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--started",required=True);main(ap.parse_args().started)
