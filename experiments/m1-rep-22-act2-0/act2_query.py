"""Act II legal standardized queries with the independent PERF-1 entry cache."""
from collections import Counter
from hashlib import sha256
import sys
from time import perf_counter

from act2_entry import HERE, named_run, open_pin, pin, read, save
from official20 import ARM
from native22 import Native, p
from runtime20 import Lab


def compare(a,b):
    from act2_play import without_times
    assert without_times(a)==without_times(b)


def replay_jobs(lab, seed, query, invalid):
    items=[p.full(seed,task="C",open=True,outer_query=q,paired_audit=[]) for q in [query,*invalid]]
    actual,*rejected=lab.check.check(items)
    assert actual["outer_root"]["entered"]["act"]==2
    assert all(r["status"]=="UnsupportedEntry" for r in rejected)
    return [r["reason"] for r in rejected]


class Standard(Lab):
    def __init__(self, output, binary, proof):
        import official20
        official20.RAW=output/"query-runtime"
        official20.RAW.mkdir()
        super().__init__()
        self.lab.close()
        self.check.close()
        sys.path.append(str(HERE.with_name("m1-rep-21-perf-1")))
        from proof_adapter import NativeBuildProof
        self.lab=Native(binary,True)
        self.check=NativeBuildProof(proof,meters=True)

    def collect_battle(self,seed,query,arm):
        original=self.bridge
        self.bridge=self.lab
        try:
            return self.run(p.full(seed,infer=True,extended=True,outer_query=query,act2_chance=True),arm)
        except KeyError as err:
            received=read(self.lab.work/"episodes.json")
            raise RuntimeError(f"Query {query['enc']} seed {seed}: {received[0].get('reason',err)}") from err
        finally:
            self.bridge=original


def run(output,native,analysis):
    from infer_bv import Predictor
    from enemy_features import registry

    artifact=read(named_run(native)/"artifact.json")
    binary=open_pin(artifact["binary"])
    proof=open_pin(artifact["act2_proof"]["binary"])
    path=named_run(analysis)/"act2-natural-atlas.json.gz"
    atlas=read(path)
    groups={}
    for witness in atlas.values():
        room=witness["entry"]["room"]
        tier="Ordinary" if room in ("Weak","Normal") else room
        groups.setdefault(tier,[]).append(witness)
    chosen=[]
    for tier,roots in sorted(groups.items()):
        by_seed={}
        for r in roots:
            if r["outside_entry"]["act"]==2 and r["native_entry_action"].startswith("Move {"):
                by_seed.setdefault(r["seed"],r)
        group=sorted(by_seed.values(),key=lambda r: sha256(str(r["seed"]).encode()).digest())[:2]
        chosen.extend((tier,witness) for witness in group)
    assert {k for k,_ in chosen}=={"Ordinary","Elite","Boss"}
    cases=[]
    for tier,witness in chosen:
        source=witness["outside_entry"]
        seed=witness["seed"]
        enc=witness["entry"]["enc"]
        for hp in ("full","actual",max(1,source["max"]//3)):
            key=int.from_bytes(sha256(f"rep22/natural-entry/{seed}/{enc}".encode()).digest()[:8],"little")
            cases.append(dict(seed=seed,tier=tier,source=source,natural_entry=witness["entry"],
                         query=dict(act2_standard=True,prefix=witness["prefix"][:-1],enc=enc,hp=hp,key=key)))
    save(output/"plan.json",dict(atlas=pin(path),artifact=artifact,cases=cases))
    lab=Standard(output,binary,proof)
    rows=[]
    begin=perf_counter()
    try:
        first=cases[0]
        q=first["query"]
        negative=replay_jobs(lab,first["seed"],q,[q|{"hp":0},q|{"enc":"VANTOM_BOSS"},q|{"prefix":[65535]},q|{"act2_standard":False}])
        assert negative==["entry_hp_out_of_range","outside_region_pool","masked_or_absent_action","unsupported_source_context"],negative
        lab.check.receipts.clear()
        for index,item in enumerate(cases):
            query=item["query"]
            seed=item["seed"]
            assert query["enc"] not in registry()
            reasons=[]
            for hp in (1,item["source"]["max"]):
                try:
                    Predictor.resolve(item["source"],query["enc"],hp)
                except ValueError as err:
                    reasons.append(str(err))
                else:
                    raise AssertionError("Act II query unexpectedly admitted by the frozen BV64 contract")
            world,data=lab.collect_battle(seed,query,ARM)
            assert world["outer_root"]["source"]["act"]==world["outer_root"]["entered"]["act"]==2
            meters={}
            proofs={}
            for enable in (False,True):
                from copy import deepcopy
                lab.check.cache=enable
                cache="cached" if enable else "uncached"
                proofs[cache]=lab.prove_battle(seed,query,ARM,world,deepcopy(data))
                meters[cache]=lab.check.receipts.copy()
                lab.check.receipts.clear()
            compare(proofs["cached"],proofs["uncached"])
            record=dict(case=item,proof=proofs["cached"],meters=meters,bv_contract_rejection=reasons)
            save(output/"completed"/f"{index:03d}.json.gz",record)
            rows.append(record)
            print(item["tier"],query["enc"],query["hp"],proofs["cached"]["status"],flush=True)
    finally:
        lab.close()
    raw=output/"queries.json.gz"
    save(raw,rows)
    counts=Counter("full" if r["proof"]["verified"] else "technical" for r in rows)
    save(output/"result.json",dict(cases=len(rows),counts=counts,negatives=negative,
        blocked_bv_cases=len(rows),raw=pin(raw),wall_s=perf_counter()-begin))
