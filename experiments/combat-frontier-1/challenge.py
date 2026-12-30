from matrix import *
def pluslock():
    stamp('Plus',dict(cells='F24-29',forecasts=[4,7],depths=[22,25],rules='OP4 controlled public process. No tail, no price substitution. If unfinished mass remains, report truncated paid separately and extend fixed-policy evaluation.',modes='A1 time A2 clock everywhere. plan vs plan0 for domains without mid-turn reveals. HR uses direct triggered K7. No tuning. Revalue first conflicting actual opening under optimal continuation.',extra='If OP4 lab entry can be cold started, 2 witnesses per cell, budget 4 vs 7 on same original seeds, never train.'),[])
def plus():
    for c in range(24,30):
        for end in [4,7]:
            v='A1,time,A2,clock,'+('K7'if c in (26,29)else 'plan,plan0')
            sweep(c,end,v,'X',(22,25))
    collect('X',range(24,30),[4,7],[22,25])
if __name__=='__main__':globals()[sys.argv[1]]()
