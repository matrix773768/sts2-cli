"""Confirm once, including unfavorable development arms. Every entry counted once."""
from adapt11 import *
def lock():
    verify('M');verify('S')
    d=read(H/'matches/development/order.json')
    costs={m:sum(l[-1][2] for l in d['order']if l[2]==m) for m in d['arms']}
    choice=min(['Extra2','Extra5'],key=lambda m:abs(costs[m]-costs['KB']))
    assert choice=='Extra2'
    hard=cases('hard');short=cases('short')
    assert len(hard)==154 and len(short)==64
    assert set(r['id']for r,b in hard)==set(r['id'] for r,b in read(OLDH/'confirm.gz'))
    for g,v in zip(('hard','short'),(hard,short)):
        log(H/f'panel-{g}.gz',v)
        for i in range(2):log(H/f'panel-{g}{i}.gz',v[i::2])
    fixed=list(jobs('fixed'))
    assert len(fixed)==96
    log(H/'fixed.gz',fixed)
    base=['P','T','Compat','PNew','Plan','KB','All','PlanE']
    hard=base+['KA','K0','Fast',choice]
    plan=dict(parent=digest(D/'M.json'),hard=hard,short=base,hard0=hard,hard1=hard,short0=base,short1=base,dev=costs,
        candidate='KB seed 110 as locked. Extra2 minimizes dev total active time gap. PlanE exploratory 1 forecast per distinct C1 only, no reuse in R. All keeps tie trunk only. No W in any real role.',
        primary='KB vs Plan. 154 historical F10 battle only. Within donor x cell then equal donors and equal cells. 10000 paired whole donor resamples seed 11021. +.5 HP, lower95>0, win point >=0. Basic point >=-.5 HP and >=-1pp, CI separate. Timing total .90-1.10, mean per fight <=20x P; report both ratio of sums and mean ratios.',
        secondary='Only after primary, KB vs KA 96 paired fixed mean HP incl identical, +.25 and donor lower>0. Others descriptive. Short first 16 by hash per cell separate. Cross NB/BN all 154, first regular final vs rest, recompute every trajectory.',
        fixed='96 archived menus. Plan adaptive, KB KA K0 adaptive + same C batch + frozen Plan branch. Dedup adaptive picks, Plan closest final competitor, deterministic hash random alternative. Independent Plan conditional continuation 16 columns after commitment (offset 4), TREE10 first 16 roots 4 columns (offset 5), extra Plan first 8 roots 32 columns (offset 6). No selection on labels. V all identical first C per action >=2 (8+ main), train split by current HP<40. Simulation diagnostic first 2 held off vs rest. Brier 6/5 first eligible, W top1/4 & 4 native attempts; cluster by donor.',
        clocks='2 independent single-thread interleaved rings, hashed parity per group, reverse entire schedules. No other bulk jobs while timing. After cold/timing run fixed replay jobs. Exact settlement and terminal override, no fallback, failed shards retained and replaced in full. Freeze protocol patches before repeating affected scope.')
    pin('CONFIRM',plan,[D/'M.json',H/'fixed.gz',H/'evidence.json',H/'matches/development/order.json',H/'verify_dev0.json',
        *sorted(H.glob('panel-*.gz')),*sorted(E.glob('*.py')),*sorted((H/'models').glob('main*'))])
    print(guard(),costs)
if __name__=='__main__':lock()
