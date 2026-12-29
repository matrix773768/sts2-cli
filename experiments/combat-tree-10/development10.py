"""Summarise the paired pilots without treating development as confirmation."""
from tables10 import *
from summary10 import matrix
def build():
    rows=[]
    for label in ('pilot','strong','domain','confirm','deep'):
        d=matrix(label)
        for key in ['all','hard']+CELLS:
            group=[e for e in d if key in ('all',e[1])or (key=='hard'and e[1][1:]in('Elite','Boss'))]
            if not group:continue
            win=[r[4]for r in group];hp=[r[3] for r in group]
            rows.append(dict(arm=label,cell=key,n=len(group),hp=round(mean(hp),5),net=sum(win),saved=win.count(1),
              lost=win.count(-1),favorable=sum(x>0 for x in hp),unfavorable=sum(x<0 for x in hp),v30=sum(r[-1]=='v30'for r in group),
              cutoff=label=='strong',switches=sum(r[6]['swaps']for r in group),ms=round(mean(x[5]for x in group),3)))
    export('DEV.csv',rows)
    for j in (39,44,109):
        m=get(f'incidents/math-1Elite-{j}.gz')
        assert m['error'] and len(m['tape'])>0
    info('development',len(rows))
if __name__=='__main__':build()
