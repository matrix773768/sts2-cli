"""Read-only access to completed owners for overlap of independent audits with remaining searches."""
from domain4 import *
import rp_readback3 as audit
from rp_check4 import accounted,tests
from rp_cold3 import certify


if __name__=="__main__":
    check()
    verify_backend()
    tests()
    audit.accounted=audit.ledger.accounted=accounted
    audit.ledger.audit=audit.inspect
    folder=JOB/"study/main"
    final=sys.argv[1]=="final"
    if final:
        assert (folder/"done.json").exists()
    for t in read(folder/"plan.json")["assign"]:
        if (folder/t["arm"]/str(t["seed"])/"complete.json").exists():
            print(audit.ledger.owner("main",t["arm"],t["seed"])["path"],flush=True)
        else:
            assert not final
    if final:
        certify("main")
