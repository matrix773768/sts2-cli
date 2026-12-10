"""Run the previous legacy-reader comparison against this study's immutable jobs."""
import sys

from state import HERE, ROOT

sys.path.insert(0,str(HERE.with_name("throughput-3")))
import audit_host

audit_host.ROOT=ROOT

if __name__=="__main__":
    audit_host.main()
