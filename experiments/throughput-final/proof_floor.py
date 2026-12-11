"""Physical length-matched oracle replay with all historical conditional proofs and evidence."""
from collections import Counter
import gzip
import os
from pathlib import Path
import sys
from time import process_time_ns, perf_counter_ns

from common import Archive, ASSET, HERE, TP8, check_disk, frozen_cases, sha, write
sys.path[:0]=[str(HERE.with_name(k)) for k in ("throughput-1.1","throughput-1","throughput-3")]
import stability_entry
from bench import Standard, ARM, p, combined, digest, open_pin, query_for
from client import Client
from host_pipeline import HostStudy
from monitoring import own_account

def main():
    home=Path(os.environ["TP_FINAL_HOME"])
    arc=Archive()
    selected=[c for c,detail in frozen_cases(arc.get(TP8/"capacity-mixed/panel.json.gz")["cases"]) if detail]
    rows={r["id"]:r for r in arc.get(TP8/"cap-mix-o96-first/tp8-validated.json.gz")["rows"]}
    binary=open_pin(arc.get(TP8/"native-q8-final/artifact.json")["binary"])
    proof_exe=open_pin(stability_entry.read(stability_entry.TP1/"verifier-bound/artifact.json")["binary"])
    d=open_pin(stability_entry.read(TP8.with_name("throughput-6")/"study.json")["upstream"]["d"])
    os.environ.update(TP3_PROJECTOR=str(d),TP8_ARM="o96",TP8_AUDIT="1",TP71_QUEUE="1",TP6_MODE="actor",TP6_SCORE_ROWS="indexed",TP2_MODE="EK")
    lab=Standard(home/"tmp",binary,proof_exe)
    result=[]
    try:
        lab.check.close()
        lab.check=client=Client(proof_exe,"tp1-pipe")
        client.compact,client.window,client.profile=True,8,True
        HostStudy("D",lab)
        original=lab.lab.run
        for case in selected:
            check_disk()
            body=arc.get(ASSET/rows[case["id"]]["file"]["path"])
            old=body["proof"]
            seed,query=case["menu"]["seed"],query_for(case)
            assert seed==old["seed"] and query==old["query"]
            lab.lab.run=lambda job,*args,**kw:original(dict(job,search=False,force=old["actions"]),*args,**kw)
            client.check([p.full(seed,task="C",open=True,outer_query=query,paired_audit=old["actions"])])
            client.receipts.clear()
            host0=process_time_ns()
            native0=own_account(lab.lab.proc._handle)[0] if lab.lab.proc else 0
            proof0=own_account(client.proc._handle)[0]
            start=perf_counter_ns()
            world,data=lab.collect_battle(seed,query,ARM)
            assert world["tape"]==old["actions"] and not world["search_log"]
            # The search answers are historical, not inferred online. Only the independent
            # verifier may mark new checks successful. Clear all historic success flags.
            world["search_log"]=old["queries"]
            for key in ("b","c"):
                data[key+"_receipts"]=old["conditional_"+key.upper()]
                for group in data[key+"_receipts"]:
                    for item in group["samples"]:
                        if "verified" in item:
                            item["verified"]=False
                        item.pop("proof",None)
            checked=combined(lab,client,seed,query,world,data,Counter())
            assert checked["verified"] and not checked["invalid"] and checked["short_verified"]==old["short_verified"]
            assert digest(checked)==body["digest"]
            # The full original evidence layout, including observed menu bindings.
            body.update(proof=checked,meters=client.receipts)
            compressed=gzip.compress(p.orjson.dumps(body),compresslevel=1,mtime=0)
            name=f"historical-quotes-{case['id']}.json.gz"
            temp=home/(name+".writing")
            temp.write_bytes(compressed)
            temp.rename(home/name)
            signature=sha(compressed)
            result.append(dict(id=case["id"],seed=seed,act=case["act"],tier=case["tier"],
                shorts=checked["short_verified"],target_sha=body["digest"],actual=len(checked["actions"]),
                verifier_ns=own_account(client.proc._handle)[0]-proof0,collector_ns=own_account(lab.lab.proc._handle)[0]-native0,
                host_ns=process_time_ns()-host0,wall_ns=perf_counter_ns()-start,bytes=len(compressed),file=name,sha256=signature))
    finally:
        lab.close()
    write(home/"measurements.json.gz",result)
    write(home/"sources.json.gz",list(arc.checked.values()))


if __name__=="__main__":
    main()
