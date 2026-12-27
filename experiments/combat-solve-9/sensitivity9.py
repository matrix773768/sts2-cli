"""Lightweight descriptive checks. All observations are DEV. Never used for tuning."""
from common9 import *
from fractions import Fraction
from statistics import mean
from math import comb
def stats(name):
    rows=csvread(DOC/(name+'-PAIRS.csv'))
    result=[]
    for room in ('Normal','Weak'):
        for arm in sorted({v['arm'] for v in rows}):
            x=[v for v in rows if v['room']==room and v['arm']==arm]
            if not x:continue
            assert len(x)==len(set(r['donor']for r in x))
            gains=[int(v['saved'])for v in x]
            better=sum(n>0 for n in gains)
            worse=sum(n<0 for n in gains)
            m=better+worse
            sign=min(1,2*Fraction(sum(comb(m,k) for k in range(min(better,worse)+1)),2**m))
            counts=sum(v['base']=='0' for v in x)
            harm=sum(int(v['loss'])for v in x if v['base']=='0')
            diff=[int(v['potions'])-int(w['potions']) for v,w in zip(x,[v for v in rows if v['room']==room and v['arm']=='r'],strict=True)]
            result.append(dict(room=room,arm=arm,entries=len(x),r_zero=counts,loss_on_zero=harm,
                different_loss=m,better=better,worse=worse,sign_two_sided=float(sign),
                save_without_best=(sum(gains)-max(gains))/(len(x)-1),
                save_without_worst=(sum(gains)-min(gains))/(len(x)-1),
                potion_more=sum(n>0 for n in diff),potion_less=sum(n<0 for n in diff)))
    table(name+'-SENSITIVITY.csv',result)
if __name__=='__main__':
    for name in sys.argv[1:]:stats(name.upper())
