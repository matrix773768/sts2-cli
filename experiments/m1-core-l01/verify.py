"""Offline result integrity, plus fail-closed importer and deterministic development replay."""
import copy
import gzip
import json
import sys
import time
from pathlib import Path
from evaluate import HERE,E,WEIGHTS,PIN,PANELS,produce,sha,read,dump

def main():
    start=time.perf_counter()
    exe=Path(sys.argv[1]).resolve()
    freeze=read(E/"freeze.json")
    assert sha(exe)==freeze["binary"] and sha(WEIGHTS)==PIN==freeze["weights"]
    assert sha(HERE/"synthetic.rs")==freeze["source"] and sha(HERE/"protocol.md")==freeze["protocol"]
    jobs=read(HERE.parent/"m1-core5g/evidence/dev-battles.json")[:1]
    bad=[copy.deepcopy(jobs[0]) for _ in range(3)]
    bad[0]["spec"]["deck"][0]["id"]="INVALID_CARD"
    bad[1]["spec"]["deck"][0]["upgrade"]=2
    bad[2]["spec"]["encounter"]="INVALID_ENCOUNTER"
    rows,_=produce(exe,"negative-and-repeat",jobs+bad,ntrace=1,fixture=True)
    witness=json.load(gzip.open(E/"dev-witness.gz"))
    assert all(rows[0][k]==witness[k] for k in ["trace","fixture","deck","enemies","steps","turn","status","end"])
    assert all(r["status"]=="unsupported" and not r["terminal"] for r in rows[1:])
    summary=read(E/"summary.json")
    for panel,n in [("6b2",384),("6a",640)]:
        data=json.load(gzip.open(E/(panel+"-rows.gz")))
        assert len(data)==n and summary[panel]["arms"]["L0"]["n"]==n
        assert sum(r["status"]=="Victory" for r in data)==summary[panel]["arms"]["L0"]["wins"]
        traces=json.load(gzip.open(E/(panel+"-traces.gz")))
        for t in traces:
            for st in t["trace"]:
                assert len(st["menu"])==len(st["logits"]) and st["index"]==st["logits"].index(max(st["logits"]))
    dump("verification.json",dict(negative_cases=[r["reason"] for r in rows[1:]],unchanged_dev_trajectory=True,elapsed=time.perf_counter()-start))
if __name__=="__main__":main()
