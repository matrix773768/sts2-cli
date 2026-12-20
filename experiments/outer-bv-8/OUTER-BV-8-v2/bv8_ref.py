"""Read-only score and allocation references. Python 3.10+, standard library."""
from math import isfinite, fsum
from argparse import ArgumentParser

def weights(t):
    """t = public progress, zero at start, one at final pre-Boss layer."""
    if not isfinite(t) or not 0 <= t <= 1:
        raise ValueError('invalid progress')
    lo, mid, hi = (.60,.30,.10), (.30,.35,.35), (0.,0.,1.)
    a,b,x = (lo,mid,2*t) if t <= .5 else (mid,hi,2*t-1)
    return tuple((1-x)*u+x*v for u,v in zip(a,b))

def choose(rows, legacy, skip, t, arm='P'):
    """Native ID -> [normal_mean, elite_mean, public_boss], after ensemble.
    Use mapping insertion order for physical card display order. Skip last.
    Ineligible menus are handled by caller, numerical errors must propagate.
    """
    if len(rows)!=4 or legacy not in rows or skip not in rows or arm not in ('F','P','T'):
        raise ValueError('check projection and arm')
    w=weights(t)
    if arm=='F': w=(0.,.5,.5)
    if any(len(row)!=3 or not all(map(isfinite,row)) for row in rows.values()):
        raise ValueError('prediction error')
    scores={k:fsum(x*y for x,y in zip(w,row)) for k,row in rows.items()}
    best=min(scores.values())
    ids=[k for k in rows if scores[k]==best]
    pick=legacy if legacy in ids else next((k for k in ids if k!=skip),skip)
    if arm=='T' and scores[skip]-best < .5: pick=skip
    return pick,scores

def capacity(seconds, rate, arms, margin=.75):
    """Whole paired worlds in remaining confirmation window, not single runs."""
    if not all(map(isfinite,(seconds,rate,margin))) or seconds<0 or rate<=0 or arms<2 or not 0<margin<=1:
        raise ValueError('invalid throughput inputs')
    n=int(seconds*rate*margin/arms)
    return {'worlds_upper_plan':n,'64_world_blocks':n//64,'assigned_runs_at_full_blocks':(n//64)*64*arms}

def test():
    assert weights(0)==(.6,.3,.1) and weights(.5)==(.3,.35,.35) and weights(1)==(0.,0.,1.)
    for i in range(101):
        w=weights(i/100)
        assert abs(sum(w)-1)<1e-12 and min(w)>=0
    x={17:[0.,7.,13.],33:[4.,7.,3.],1:[4.,7.,9.],25:[3.,7.,9.]}
    assert choose(x,1,25,0)[0]==17 and choose(x,1,25,1)[0]==33
    assert choose(x,1,25,0,'F')[0]==33
    y=dict.fromkeys((25,33,17,1),(2.,2.,2.))
    assert choose(y,17,25,.3)[0]==17 and choose(y,17,25,.3,'T')[0]==25
    y[17]=(3.,3.,3.)
    assert choose(y,17,25,1)[0]==33
    y[1]=(1.5,)*3
    assert choose(y,17,25,1,'T')[0]==1
    y[1]=(1.51,)*3
    assert choose(y,17,25,1,'T')[0]==25
    y[1]=(float('nan'),)*3
    try: choose(y,17,25,0)
    except ValueError: pass
    else: raise AssertionError('nonfinite')
    assert capacity(7200,.75,4)['worlds_upper_plan']==1012
    print('bv8_ref OK')

if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--seconds',type=float)
    p.add_argument('--rate',type=float)
    p.add_argument('--arms',type=int,default=4)
    a=p.parse_args()
    if a.seconds is None and a.rate is None: test()
    elif None in (a.seconds,a.rate): p.error('both --seconds and --rate required')
    else: print(capacity(a.seconds,a.rate,a.arms))
