"""Streaming readback: hash every byte, decode the actual proof without materializing the training views."""
from domain3 import *
import rp_audit3 as ledger
from rp_audit3 import orjson,gzip,sha256,accounted,stream,digest,structure
from io import BytesIO


def header(ref):
    payload=(ASSET/ref["path"]).read_bytes()
    assert len(payload)==ref["bytes"] and sha256(payload).hexdigest()==ref["sha256"]
    # Canonical JSON has the large redundant world projection last. Fail over to full decode.
    with gzip.GzipFile(fileobj=BytesIO(payload)) as fp:
        data=b""
        while block:=fp.read(512*1024):
            data+=block
            pos=data.find(b',"verified":true,"world":')
            if pos>=0:
                return orjson.loads(data[:pos]+b',"verified":true}')
        return orjson.loads(data)


def inspect(t,totals,chain=False):
    if not chain and t["status"] not in ("Death","Victory"):
        return ledger_full(t,totals,chain)
    record=header(t["ref" if chain else "file"])
    assert record["verified"] and record["seed"]==t["seed"] and record["identity"]=="O96-SF8"
    expect=("Victory" if t["win"] else "Death") if chain else t["status"]
    assert record["status"]==expect
    q=record["search"]
    accounted(q,record)
    for k in "bc":
        for key in ("_samples","_verified","_transitions"):
            assert q.get(k+key,0)==t["profile" if chain else "bc"].get(k+key,0)
            totals[k+key]+=q.get(k+key,0)
    proof=record["proof"]
    bounds=proof["boundary"]
    assert bounds["victory"]==(expect=="Victory") and bounds["death"]==(expect=="Death")
    totals["verified"]+=1
    totals["streamed"]+=1
    totals["steps"]+=bounds["steps"]
    totals["prefix"]+=record["prefix"]
    totals["fights"]+=len(proof["actual"]["settlements"])
    totals["proof_cpu"]+=record["cpu_proof"]
    totals["run_cpu"]+=record["cpu_run"]
    if chain:
        assert record["prefix"]==t["cut"] and t["steps"]+t["cut"]==bounds["steps"]
        engine,actor=stream(t["tag"],t["seed"],t["index"])
        assert t["actor"]==actor==record["policy_seed"] and t["key"]==str(engine)
        assert record["draw"][0]==t["seed"] and record["draw"][2]==engine
        assert t["who"]==record["identity"] and not record["result"]["invalid"]
        totals["contests"]+=len(t["bouts"])
    else:
        assert not record.get("draw") and bounds["steps"]==t["steps"]
        if t.get("marks"):
            assert digest(t["public"])==t["full_features"] and structure(t["public"])==t["mechanism"]


ledger_full=ledger.audit


if __name__=="__main__":
    check()
    verify_backend()
    ledger.audit=inspect
    ledger.run(*sys.argv[1:])
