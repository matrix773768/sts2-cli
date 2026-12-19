"""Re-run historical risk cases without changing the promoted policy."""
from time import perf_counter
import traceback

from paths20 import OUT, RAW, ROUTE, pin, save, sha
from official20 import BattleKernel
import safety22 as legacy


def run():
    start=perf_counter()
    session=BattleKernel()
    # The historical tools rerun B2/GB2 under their own identities.
    # Redirect all new receipts, retaining the prior evidence byte for byte.
    legacy.RAW_BOOT=RAW/"safety"
    rows={}
    failures=[]
    try:
        for name,check in (("historical",legacy.legacy_history),("guarded_cap",legacy.shared_cap),
                           ("public_top",legacy.public_top)):
            try:
                rows[name]=check(session)
            except Exception:
                failures.append(dict(name=name,error=traceback.format_exc()))
                session.reset()
        current=[]
        for seed in (4022011063,4022011911,4021931547,4021910781):
            world,result=session.actual(seed,trace=True)
            assert result["verified"],result.get("failure")
            raw=RAW/"safety"/f"baseline-{seed}.json.gz"
            save(raw,dict(world=world,result=result))
            current.append(dict(seed=seed,status=result["status"],verified=True,steps=result["steps"],
                       longest=max((q["longest"] for q in result["terminal"]),default=0),
                       provisional_failures=sum("failure" in sample for k in ("b_receipts","c_receipts")
                            for quote in result[k] for sample in quote["samples"]),file=pin(raw)))
        rows["official"]=current
    finally:
        session.close()
        save(OUT/"safety.json",dict(rows=rows,failures=failures,unguarded_official=True,
             source=sha(ROUTE/"act-termination-focused.json"),seconds=perf_counter()-start))
    assert not failures,failures


if __name__=="__main__":
    run()
