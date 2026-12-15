"""Close out every search Victory including marginal overruns."""
from domain4 import *
from rp_cold3 import certify

if __name__=="__main__":
    check()
    verify_backend()
    for tag in sys.argv[1:]:
        assert (JOB/"study"/tag/"done.json").exists()
        certify(tag)
