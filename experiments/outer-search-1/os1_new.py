"""Development-only policy generators."""
from os1_stage import staged
from os1_env import *


def interaction(scale,**kwargs):
    path=JOB/"fits/pair/matrix.json"
    fit=read(path)
    p=staged(**kwargs)
    p.update(method="adapter",adapter="quadratic",scale=scale,pair=fit["table"],evidence=pin(path))
    return p


def proposals(tag):
    if tag=="pair":
        standard=dict(skips=(0.,0.,0.),safety=(0.,0.,0.))
        return [("soft",interaction(.11,**standard)),("strong",interaction(.35,**standard)),
            ("reverse",interaction(-.11,**standard)),
            ("second",staged(start=16,**standard)),
            ("first",dict(staged(**standard),end=15)),
            ("late",interaction(.18,start=10,skips=(0.,0.,.004),margins=(.01,.009,.009)))]
    from os1_propose import next_policies
    return next_policies(tag)
