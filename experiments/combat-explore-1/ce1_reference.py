"""Portable examples for COMBAT-EXPLORE-1. Python 3.10+, no game or GPU.
This checks arithmetic and time boundaries only. It is not a FULL validator.
"""
from dataclasses import dataclass, asdict
import math
import json
from pathlib import Path

@dataclass(frozen=True)
class Plan:
    blocks: int
    steps: int
    supply: int
    rooms: int
    starts: int

    def summary(self):
        # Two room types. Each has 20 natural + 20 synthetic + 14 N-only.
        roots = self.blocks * 2 * (20 + 20 + 14)
        paid = roots + self.blocks * 2 * 2
        per_arm = self.blocks * 2 * 2 * (7 + 6 + 1)
        return dict(**asdict(self), roots=roots, production=paid,
                    pairs=self.blocks*4, per_arm=per_arm,
                    exploration_allowed=per_arm//2, updates_all=9*self.steps,
                    draws_per_model=160*self.steps,
                    arena=self.rooms*2*(1+3*3), full_runs=self.starts*3)

PLANS = {'S':Plan(32,512,768,256,128), 'M':Plan(64,1024,1536,512,256),
         'L':Plan(128,2048,3072,1024,512)}

def mechanism_weight(n, median):
    if n < 0 or median < 0:
        raise ValueError('negative count')
    return min(3.,max(.5,math.sqrt((median+10)/(n+10))))

def opportunity_probability(weights):
    # Input is a dictionary of unique, currently eligible and untried labels.
    if not weights:
        return 0.
    return -math.expm1(-.45*max(weights.values()))

def td_reference(hp, pred_loss, terminal_hp, *, wait_from=None,
                 resume_c=None, ended_before_wait=False, lam=.70):
    """C1,...,Cn are chronological pre-draw boundaries in one verified battle.
    wait_from is precommitted turn J, None for greedy.
    resume_c is the first boundary known to start a permanently greedy suffix
    BEFORE revealing the following turn. None means no such C exists.
    ended_before_wait is a verified fact, never inferred from non-trigger.
    Returns per-C targets in signed net HP loss. None marks excluded rows.
    """
    if terminal_hp is None or not 0 <= lam <= 1:
        raise ValueError('unresolved outcome or invalid lambda')
    n = len(hp)
    if len(pred_loss)!=n or not all(math.isfinite(x) for x in [*hp,*pred_loss,terminal_hp]):
        raise ValueError('invalid chain')
    w = [None]+[h-l for h,l in zip(hp,pred_loss)]
    g = [None]*(n+1)
    cut = None
    if wait_from is None:
        if resume_c is not None or ended_before_wait:
            raise ValueError('greedy path with inconsistent flags')
        start = 1
    else:
        if wait_from not in (1,2,3):
            raise ValueError('invalid J')
        if ended_before_wait:
            if resume_c is not None or n >= wait_from-1:
                raise ValueError('inconsistent termination before wait')
            start = 1
        else:
            cut = wait_from-1
            if cut > n or (resume_c is not None and not wait_from<=resume_c<=n):
                raise ValueError('inconsistent boundary order')
            start = resume_c if resume_c is not None else n+1
    # The end of a certified prefix is only a bootstrap anchor, not a target.
    if cut:
        v = w[cut]
        for i in range(cut-1,0,-1):
            v = (1-lam)*w[i+1] + lam*v
            g[i] = v
    if start <= n:
        g[n] = terminal_hp
        for i in range(n-1,start-1,-1):
            g[i] = (1-lam)*w[i+1] + lam*g[i+1]
    return [None if v is None else h-v for h,v in zip(hp,g[1:])]

def self_test():
    assert __debug__
    md=Path(__file__).with_name('COMBAT-EXPLORE-1.md').read_text(encoding='utf8')
    for name,plan in PLANS.items():
        d=plan.summary()
        assert d['production']==112*plan.blocks
        assert d['per_arm']==56*plan.blocks
        assert d['pairs']*20==plan.blocks*80
        assert d['steps']%256==0
        row=next(x for x in md.splitlines() if x.startswith('| '+name+' |'))
        values=[int(s.strip().replace(',','')) for s in row.split('|')[2:-1]]
        assert values==[d[k] for k in ('blocks','production','per_arm','steps','supply','rooms','arena','starts')]
    assert mechanism_weight(0,1000)==3
    assert mechanism_weight(1000,0)==.5
    assert opportunity_probability({})==0
    assert 0<opportunity_probability({'x':1})<opportunity_probability({'x':2})<1
    hp=[80,70,60,50,40]
    loss=[20]*5
    a=td_reference(hp,loss,10,wait_from=3,resume_c=4)
    assert a==[30,None,None,37,30], a
    b=td_reference(hp,loss,35,wait_from=3,resume_c=4)
    assert a[:3]==b[:3] and a[-1]!=b[-1]
    assert td_reference(hp[:2],loss[:2],0,wait_from=3)==[30,None]
    assert td_reference(hp,loss,0,wait_from=1)==[None]*5
    assert td_reference(hp,loss,0,wait_from=1,resume_c=3)[:2]==[None,None]
    assert td_reference([10],[2],14,wait_from=3,ended_before_wait=True)==[-4]
    assert td_reference([],[],0)==[]
    assert td_reference(hp,loss,0,lam=1)==hp
    assert td_reference(hp,loss,10,lam=0)==[30,30,30,30,30]
    for args in [dict(terminal_hp=None),dict(terminal_hp=0,wait_from=3,resume_c=2)]:
        try:
            td_reference(hp,loss,**args)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid case accepted')

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    self_test()
    print(json.dumps({'checks':'passed','plans':{k:v.summary() for k,v in PLANS.items()}},indent=2))
