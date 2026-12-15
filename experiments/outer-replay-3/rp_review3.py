"""Amortize worker startup while auditing finished panels. Never opens unfinished chain files."""
from domain3 import *
from rp_readback3 import ledger,inspect


def review(names):
    ledger.audit=inspect
    for name in names:
        if name.startswith("study/"):
            ledger.run(*name.split("/"))
        else:
            ledger.run("chain",name)


if __name__=="__main__":
    check()
    verify_backend()
    review(sys.argv[1:])
