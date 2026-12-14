"""Worker opt-in for policies with state. Existing collector and proofs are unchanged."""
import os1_worker as core
from os1_router import Router
import sys
original_init=core.initialize
original_run=core.run_one


def choose(raw,policy,unused):
    global router
    from rl_policy import public_request
    assert unused is None
    if router is None:
        router=Router(policy,core.gate)
    return router.decide(public_request(raw))


def initialize(p):
    core.choose=choose
    original_init(p)


def family(seed):
    global router
    router=None
    return original_run(seed)


if __name__=="__main__":
    core.initialize=initialize
    core.run_one=family
    core.pool(sys.argv[1])
