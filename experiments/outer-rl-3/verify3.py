"""Check the delivered interruption ledger, checkpoint chain and replay denominators."""
from night import *
import gzip, orjson
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from replay3 import get,history,surviving


def main():
    assert __debug__, "Checks require a normal Python interpreter"
    verify_backend()
    for path in HOME.glob("*.py"):
        compile(path.read_bytes(),str(path),"exec")
    report=read(HOME/"recovery.json")
    assert report["base"]==BASE and report["state"]=="interrupted"
    assert sha256(POLICY.read_bytes()).hexdigest()==read(JOB/"start.json")["official"]
    index=HOME/"external-index.json.gz"
    assert sha256(index.read_bytes()).hexdigest()==report["index"]["sha256"]
    refs=read(index)
    assert sum(r["bytes"] for r in refs)==report["index"]["bytes"]
    assert len({r["path"] for r in refs})==len(refs)==report["index"]["count"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for path in pool.map(open_pin,refs):
            assert path.is_relative_to(JOB)
    valid,zero=surviving()
    part=report["partial"]
    assert part["zero_filled"]=={str(k):v for k,v in zero.items()}
    assert len(valid)==part["valid"] and len(valid)+len(zero)==part["receipts"]
    target=read(JOB/"panels/check-legacy/plan.json")["seeds"]
    assert len(target)==part["planned"] and part["missing"]==[s for s in target if s not in valid]
    assert not set(valid).intersection(part["missing"])
    assert set(zero).issubset(part["missing"]) and len(part["missing"])==len(zero)+part["absent"]
    total=Counter(part["status"])
    for panel in report["complete"].values():
        assert panel["n"]==panel["status"].get("Boss2Clear",0)+panel["status"]["Death"]
        total.update(panel["status"])
    assert total=={"Death":1989,"Boss2Clear":115,"ActionLimit":1}
    old=history()
    parent=read(JOB/"models/M0.json")["checkpoint"]
    for g in range(1,4):
        c=report["checkpoints"][f"M{g}"]
        assert c["parent"]==parent and c["updates"]==192 and c["generation"]==g
        parent=c["checkpoint"]
        open_pin(parent)
        folder=(HISTORY if g==1 else JOB)/"panels"/c["block"]
        plan=read(folder/"plan.json")
        digest=sha256()
        for seed in plan["seeds"]:
            ref=get(old,folder/f"{seed}.json.gz") if g==1 else read(folder/f"{seed}.receipt.json")["file"]
            digest.update(bytes.fromhex(ref["sha256"]))
        assert digest.hexdigest()==c["experience"]
        if g>1:
            matched=report["paired"][f"G{g}"]
            win=matched["win"]
            assert (win["gained"]-win["lost"])/matched["pairs"]==win["delta"]
            md=report["complete"][c["block"]]["decisions"]
            assert sum(d["sample"] for d in md.values())==c["decisions"]
    replay=read(HOME/"replay.json")
    assert part["sha256"]==replay["check-legacy"]["sha256"]
    assert part["status"]==replay["check-legacy"]["status"]
    for k,d in replay.items():
        diffs=d["differences"]
        assert len({r[0] for r in diffs})==len(diffs)==d["diverge"]
        assert Counter(r[2] for r in diffs)==d["first"]
        assert d["diverge"]==d["base_losses_may_save"]+d["base_wins_at_risk"]
        assert d["resolved"]==d["status"]["Death"]+d["status"]["Boss2Clear"]
    hold=read(HOME/"holdout.json")
    assert not set(hold["train"]).intersection(hold["test"])
    assert sum(hold["train_menus"].values())==114590
    assert sum(x["menus"] for x in hold["results"].values())==125457
    print("Checked",len(refs),"files,",total,"; pending",len(part["missing"]))


if __name__=="__main__":
    main()
