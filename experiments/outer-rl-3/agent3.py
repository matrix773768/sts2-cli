"""Research controller. The certified lab still replays each public decision."""
import night
import rl2_rollout as roll
import rl2_timing as timer
from rl_policy import BUILD,features

def stripped(menu):
    state,actions,b=features(menu)
    assert actions[b,BUILD]==1 and actions[:,BUILD].sum()==1
    actions[:,BUILD]=0
    return state,actions,b


def initialize(spec):
    # Use the existing FULL worker; MEK changes only internal computation reuse.
    timer.initialize(spec)
    n=roll.native
    if spec["mode"]=="legacy":
        return
    method=n.POLICY.get("method","mask")
    if method in ("mask","marked"):
        roll.features=features if method=="marked" else stripped
    else:
        from bandit import choose,prepare
        prepare(n.POLICY)
        n.decide=choose
