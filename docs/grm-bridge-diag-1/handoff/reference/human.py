"""Isolated human reference. The automatic proposal and selection jobs must not import it.
A card here is (printed_cost, static_damage, static_block, is_power).
Only for uniform virtual draws. Negative costs are unplayable and excluded
from total fixed demand. Static fields are abstract units, never native outcomes.
"""
from fractions import Fraction
from itertools import combinations
from math import comb
import random


def static(cards, draw=5, energy=3):
    n = len(cards)
    if not 1 <= draw <= n or energy < 0:
        raise ValueError("unsupported domain")
    if any(len(c)!=4 or type(c[0]) is not int or
           any(type(v) is not int or v<0 for v in c[1:3]) for c in cards):
        raise ValueError("malformed printed data")
    b = sum(row[2]>0 for row in cards)
    p = sum(bool(row[3]) for row in cards)
    # counts of subsets by draw size and capped total printed demand
    counts = [dict() for _ in range(draw+1)]
    counts[0][0] = 1
    for cost,*_ in cards:
        for j in range(draw,0,-1):
            for total,num in counts[j-1].items():
                v = min(energy+1,total+max(0,cost))
                counts[j][v] = counts[j].get(v,0)+num
    den = comb(n,draw)
    return {
        "no_positive_block": Fraction(comb(n-b,draw),den),
        "first_power_position_or_n_plus_one": Fraction(n+1,p+1),
        "excess_fixed_demand": Fraction(counts[draw].get(energy+1,0),den)
    }


def values(hand, energy, threshold):
    # Each item can be used at most once, in a fixed static 0/1 budget problem.
    outcomes = {(0,0,0)}
    for cost,dmg,blk,_ in hand:
        if cost < 0:
            continue
        outcomes |= {(c+cost,d+dmg,b+blk) for c,d,b in outcomes if c+cost<=energy+1}
    best = max(d for c,d,b in outcomes if c<=energy)
    boosted = max(d for c,d,b in outcomes if c<=energy+1)
    constrained = [d for c,d,b in outcomes if c<=energy and b>=threshold]
    return boosted-best, int(bool(constrained)), max(constrained,default=0)


def panel(cards, draw=5, energy=3, threshold=10, samples=128, seed=11):
    """Small reference only. For matched interventions pass aligned hands to values()."""
    if threshold<0 or samples<1:
        raise ValueError("invalid budget")
    result = static(cards,draw,energy)
    rng = random.Random(seed)
    if comb(len(cards),draw)<=samples:
        hands = combinations(cards,draw)
    else:
        hands = (rng.sample(cards,draw) for _ in range(samples))
    rows = [values(h,energy,threshold) for h in hands]
    gain,ok,dmg = map(sum,zip(*rows))
    result.update(energy_gain=gain/len(rows),feasible=ok/len(rows),
                  damage_if_feasible=dmg/ok if ok else None, n=len(rows))
    return result


def test():
    rng=random.Random(17)
    count=0
    for n in range(1,10):
        for _ in range(10):
            cards=[(rng.randrange(-1,5),rng.randrange(9),rng.randrange(3)*5,
                    rng.randrange(4)==0) for _ in range(n)]
            d=min(n,5)
            groups=list(combinations(cards,d))
            result=static(cards,d)
            m=len(groups)
            expected=sum(not any(c[2]>0 for c in g) for g in groups)
            assert result["no_positive_block"]==Fraction(expected,m)
            expected=sum(sum(max(c[0],0) for c in g)>3 for g in groups)
            assert result["excess_fixed_demand"]==Fraction(expected,m)
            k=sum(c[-1] for c in cards)
            first=[min(s,default=n+1) for s in combinations(range(1,n+1),k)]
            assert result["first_power_position_or_n_plus_one"]==Fraction(sum(first),len(first))
            for h in groups:
                opts=[tuple(map(sum,zip(*g))) for i in range(1,d+1)
                      for g in combinations(h,i) if all(c[0]>=0 for c in g)]
                b=max([0]+[z[1] for z in opts if z[0]<=3])
                b1=max([0]+[z[1] for z in opts if z[0]<=4])
                valid=[z[1] for z in opts if z[0]<=3 and z[2]>=10]
                assert values(h,3,10)==(b1-b,int(bool(valid)),max(valid,default=0))
                count+=1
    assert panel([(1,1,0,False)]*6)["damage_if_feasible"] is None
    assert values([(0,0,10,False)],3,10)==(0,1,0)
    print("PASS 90 virtual decks,",count,"hand checks, missing vs zero")


if __name__=="__main__":
    if not __debug__:
        raise ValueError("run without -O")
    test()

