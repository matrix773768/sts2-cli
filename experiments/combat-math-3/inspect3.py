"""Tiny read-only reproduction from light receipts. No private assets or policy."""
from pathlib import Path
from fractions import Fraction
import csv
D=Path(__file__).resolve().parents[2]/'docs/combat-math-3'
def rows(name):
    with (D/name).open(encoding='utf8',newline='')as f:yield from csv.DictReader(f)
if __name__=='__main__':
    selected=('plus','g6','maintain','drop','cold-2-2','cold-2-3','cold-2-5','cold-3-2','cold-4-2')
    for r in rows('DIAGNOSTIC.csv'):
        if r['root_id']=='main-955071'and r['arm']in selected:
            q=Fraction(r['qstar_low']);v=Fraction(r['vstar_low'])
            assert q==Fraction(r['qstar_high'])and v==Fraction(r['vstar_high'])and q>=v
            print(r['arm'],r['action'],round(float(q),6),round(float(q-v),6))
    for k,a in [('R','G6'),('R','Cplus'),('RB','Cplus')]:
        z=[r for r in rows('PAIRS.csv')if (r['deck'],r['arm'])==(k,a)]
        assert len({v['master']for v in z})==len(z)==16
        savings=lambda pool:sum(int(v['base'])-int(v['X'])for v in pool)/len(pool)
        split=[savings([v for v in z if v['enc']==e])for e in ('7','0','4','19')]
        print(k,a,savings(z),sum(split)/4,sum(int(v['X_ns'])for v in z)/sum(int(v['base_ns'])for v in z))
