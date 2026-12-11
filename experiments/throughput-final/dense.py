"""Shadow exact-input reuse at full 80-sibling menu density, on two menus in each act."""
from collections import Counter, defaultdict
from contextlib import ExitStack
import os
from pathlib import Path
import sys
from time import perf_counter_ns
import numpy as np

from common import Archive, ASSET, HERE, TP8, check_disk, sha, write
sys.path[:0]=[str(HERE.with_name(k)) for k in ("throughput-1.1","throughput-1","throughput-3")]
import stability_entry
from bench import ARM, Standard, combined, digest, open_pin, query_for
from client import Client
from host_pipeline import HostStudy

def main():
    home=Path(os.environ["TP_FINAL_HOME"])
    arc=Archive()
    cases=arc.get(TP8/"capacity-mixed/panel.json.gz")["cases"]
    labels={r["id"]:r for r in arc.get(TP8/"cap-mix-o96-first/tp8-validated.json.gz")["rows"]}
    groups=defaultdict(list)
    for c in cases:
        groups[c["act"],c["menu"]["seed"]].append(c)
    chosen=[]
    for act in (1,2):
        ranked=sorted((k for k in groups if k[0]==act),key=lambda k:sha(f"final/dense/{k[1]}".encode()))
        chosen.extend(ranked[:2])
    write(home/"selection.json",[(k,[c["id"] for c in groups[k]]) for k in chosen])
    binary=open_pin(arc.get(TP8/"native-q8-final/artifact.json")["binary"])
    proof=open_pin(stability_entry.read(stability_entry.TP1/"verifier-bound/artifact.json")["binary"])
    d=open_pin(stability_entry.read(TP8.with_name("throughput-6")/"study.json")["upstream"]["d"])
    os.environ.update(TP3_PROJECTOR=str(d), TP8_ARM="o96",TP8_AUDIT="1",TP71_QUEUE="1",TP6_MODE="actor",
                      TP6_SCORE_ROWS="indexed",TP2_MODE="EK",TP6_SCORE_PROFILE="",TP71_TRACE="")
    stats=[]
    cache={}
    entity_rows=set()
    boards={}
    seen_fight=set()
    def wrap(name,original):
        def forward(table,indices,groups):
            values=table[indices.long()]
            key=(name,tuple(values.shape),int(groups),sha(values.numpy().tobytes()),sha((indices!=0).numpy().tobytes()))
            start=perf_counter_ns()
            actual=original(table,indices,groups)
            elapsed=perf_counter_ns()-start
            bits=actual.detach().numpy().tobytes()
            if key in seen_fight:
                category="within"
            elif key in cache:
                category="cross"
            else:
                category="new"
            if key in cache:
                assert cache[key]==bits
            cache[key]=bits
            seen_fight.add(key)
            meter[category+"_calls"]+=1
            meter[category+"_forward_wall_ns"]+=elapsed
            # Row reuse describes only the context-independent first embedding.
            # Dropping batch shape for entire candidate boards is deliberately
            # audited against actual outputs; the frozen FP32 kernels keep it.
            arr=values.numpy()
            masks=(indices!=0).numpy()
            meter["padded_entity_slots"]+=masks.size
            meter["real_entities"]+=int(masks.sum())
            real=arr[masks,1:].copy()
            item_width=real.dtype.itemsize*real.shape[-1]
            unique=np.unique(real.view(f"V{item_width}").reshape(-1))
            entity_rows.update((name,v.tobytes()) for v in unique)
            predictions=actual.detach().numpy().reshape(-1)
            assert len(predictions)==len(arr)
            for panel,mask,pred in zip(arr,masks,predictions,strict=True):
                board_key=(name,sha(panel[mask].tobytes()))
                if board_key in boards:
                    meter["same_candidate_input"]+=1
                    old=boards[board_key]
                    if pred.tobytes()!=old.tobytes():
                        meter["different_output_bits"]+=1
                        meter["largest_score_difference"]=max(meter["largest_score_difference"],abs(float(pred)-float(old)))
                else:
                    boards[board_key]=pred
                meter["evaluated_candidates"]+=1
            return actual
        return forward
    with ExitStack() as stack:
        lab=Standard(home/"tmp",binary,proof)
        stack.callback(lab.close)
        lab.check.close()
        lab.check=client=Client(proof,"tp1-pipe")
        client.compact,client.profile,client.window=True,True,8
        HostStudy("D",lab)
        for name,lane in lab.lanes.items():
            lane.sc.model.forward=wrap(name,lane.sc.model.forward)
        for act,seed in chosen:
            cache.clear()
            entity_rows.clear()
            boards.clear()
            group=sorted(groups[act,seed],key=lambda c:c["id"])
            assert len(group)==80
            for case in group:
                check_disk()
                seen_fight.clear()
                meter=Counter()
                client.receipts.clear()
                query=query_for(case)
                world,data=lab.collect_battle(seed,query,ARM)
                verified=combined(lab,client,seed,query,world,data,Counter())
                old=arc.get(ASSET/labels[case["id"]]["file"]["path"])
                fingerprint=digest(verified)
                assert verified["verified"] and not verified["invalid"] and old["digest"]==fingerprint
                stats.append(dict(id=case["id"],seed=seed,act=act,tier=case["tier"],digest=fingerprint,
                    short=verified["short_verified"],unique_menu_entities=len(entity_rows),hits=dict(meter)))
            print("certified diagnostic menu",act,seed,"finished",flush=True)
    write(home/"measurements.json.gz",stats)
    write(home/"sources.json.gz",list(arc.checked.values()))


if __name__=="__main__":
    main()
