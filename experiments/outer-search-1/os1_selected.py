"""FULL deployment of an already fitted four-way decision rule."""
import os1_worker as core
from os1_branch import Branch
import sys

original_init=core.initialize
original_run=core.run_one


def choose(raw,policy,unused):
    global route
    from rl_policy import public_request
    assert unused is None
    if route is None:
        route=Branch(policy)
    return route.decide(public_request(raw))


def initialize(plan):
    core.choose=choose
    original_init(plan)


def family(seed):
    global route
    route=None
    return original_run(seed)


if __name__=="__main__":
    core.initialize=initialize
    core.run_one=family
    core.pool(sys.argv[1])
