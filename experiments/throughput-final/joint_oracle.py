"""Same-fight O96 production with speculative order and evaluator forward substitutions."""
from collections import Counter
from contextlib import ExitStack
import gzip
import os
from time import perf_counter_ns

from common import Archive, ASSET, EXTERNAL, TP8, check_disk, frozen_cases, read, sha, write
from probe import ARM, HOME, Client, HostStudy, ScoreReplay, Standard, combined, cost, digest, open_pin, p, query_for, stability_entry


def main():
    arc=Archive()
    cases=[case for case,detailed in frozen_cases(arc.get(TP8/"capacity-mixed/panel.json.gz")["cases"]) if detailed]
    labels={r["id"]:r for r in arc.get(TP8/"cap-mix-o96-first/tp8-validated.json.gz")["rows"]}
    binary=open_pin(read(EXTERNAL/"build-01/binary.json")["binary"])
    proof_binary=open_pin(stability_entry.read(stability_entry.TP1/"verifier-bound/artifact.json")["binary"])
    projector=open_pin(stability_entry.read(TP8.with_name("throughput-6")/"study.json")["upstream"]["d"])
    os.environ.update(TP3_PROJECTOR=str(projector),TP8_ARM="o96",TP8_AUDIT="1",TP71_QUEUE="1",TP6_MODE="actor",
                      TP6_SCORE_ROWS="indexed",TP2_MODE="EK",TP6_SCORE_PROFILE="",TP71_TRACE="",TP6_TRACE="")
    with ExitStack() as stack:
        lab=Standard(HOME/"tmp",binary,proof_binary)
        stack.callback(lab.close)
        lab.check.close()
        lab.check=client=Client(proof_binary,"tp1-pipe")
        client.compact,client.window,client.profile=True,8,True
        HostStudy("D",lab)
        native=lab.lab.run
        scorer=ScoreReplay(lab)
        out=[]
        for index,case in enumerate(cases):
            check_disk()
            old=arc.get(ASSET/labels[case["id"]]["file"]["path"])
            seed,query=case["menu"]["seed"],query_for(case)
            tape=None
            saved=None
            # Alternate order within endpoints to reduce slow system drift.
            ablations=["branch","joint","host"] if index%2 else ["host","joint","branch"]
            for mode in ["capture","ref",*ablations,"ref-end"]:
                opts={}
                if mode=="capture":
                    opts["final_order_tape"]="capture"
                elif mode in ("branch","joint"):
                    opts["final_order_tape"]=tape
                lab.lab.run=lambda job,*args,**kwargs:native(job|opts,*args,**kwargs)
                scorer.reset()
                if mode in ("host","joint"):
                    scorer.mode="oracle"
                    scorer.saved=saved
                else:
                    scorer.mode="live"
                client.receipts.clear()
                start=cost(lab,client)
                clock=perf_counter_ns()
                world,data=lab.collect_battle(seed,query,ARM)
                if mode=="capture":
                    tape=world.pop("final_orders")
                    saved=scorer.saved
                if mode in ("host","joint"):
                    assert scorer.pos==len(saved)
                verified=combined(lab,client,seed,query,world,data,Counter())
                fingerprint=digest(verified)
                assert verified["verified"] and not verified["invalid"] and fingerprint==old["digest"]
                assert world["tp8_offers"]==old["search_offers"]
                # Each diagnostic has independent timing, verifier and storage receipts.
                payload=dict(proof=verified,meters=client.receipts,digest=fingerprint,mode=mode,
                    search_offers=world["tp8_offers"],battle_observation={"turns":world.get("turns"),"profile1":world.get("profile1")})
                raw=gzip.compress(p.orjson.dumps(payload),compresslevel=1,mtime=0)
                target=HOME/f"{case['id']}-{mode}.json.gz"
                tmp=target.with_suffix(".writing")
                tmp.write_bytes(raw)
                tmp.rename(target)
                signed=sha(raw)
                end=cost(lab,client)
                out.append(dict(id=case["id"],seed=seed,mode=mode,act=case["act"],tier=case["tier"],
                    target=fingerprint,shorts=verified["short_verified"],actions=len(verified["actions"]),
                    roots=len(verified["queries"]),branch_orders=len(tape),score_calls=len(saved),
                    host_ns=end[0]-start[0],collector_ns=end[1]-start[1],verifier_ns=end[2]-start[2],
                    wall_ns=perf_counter_ns()-clock,hash_wall_ns=scorer.hash_ns,model_wall_ns=scorer.model_ns,
                    file=target.name,sha256=signed,bytes=len(raw)))
            if (index+1)%20==0:
                print("joint oracle completed",index+1,flush=True)
    write(HOME/"measurements.json.gz",out)
    write(HOME/"sources.json.gz",list(arc.checked.values()))


if __name__=="__main__":
    main()

