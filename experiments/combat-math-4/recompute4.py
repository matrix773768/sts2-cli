"""Reproduce the principal comparisons without the workspace, binaries or external assets."""
from pathlib import Path
from fractions import Fraction as F
import csv
base=Path(__file__).resolve().parents[2]/'docs/combat-math-4'
def read(name):
    with (base/name).open(encoding='utf-8',newline='')as f:return list(csv.DictReader(f,strict=True))
def main():
    q=read('QUOTES.csv');assert len(q)==105
    for v in read('COSTS.csv'):
        rows=[r for r in q if r['arm']==v['arm']and ('RB'if r['mask']=='12'else r['group'])==v['group']]
        assert len(rows)==int(v['n'])
        diffs=[F(r['Qstar'])-F(r['Vstar'])for r in rows if r['Qstar']]
        loss=None
        if diffs:
            assert len(diffs)==len(rows)and min(diffs)>=0
            loss=float(sum(diffs));assert abs(loss-float(v['regret']))<1e-9
        cpu=sum(float(r['cpu_ns'])for r in rows)*1e-6
        assert abs(cpu-float(v['cpu_ms']))<1e-9
        print(v['group'],v['arm'],len(rows),round(loss,6)if loss is not None else '?',round(cpu,4))
    pairs=read('PAIRS.csv');assert len(pairs)==8 and all(r['status']=='FULL'for r in pairs)
    print('D2, C1 totals',[(sum(int(r[a])for r in pairs),sum(int(r[a+'_cpu'])for r in pairs)/1e6)for a in ['D2','C1']])
    print('chance checks',sum(int(v['certificates'])for v in read('CHANCE.csv')))
if __name__=='__main__':main()
