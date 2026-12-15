"""One-pass manifests for both ledgers and independent proof objects."""
from domain4 import *
from rp_review3 import review
import rp_readback3 as audit
from rp_check4 import accounted,tests

if __name__=="__main__":
    check()
    verify_backend()
    tests()
    audit.accounted=audit.ledger.accounted=accounted
    review(sys.argv[1:])
