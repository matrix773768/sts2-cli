"""Predeclared panels split by the actual public gate, for attribution only."""
from tables10 import *
def scope():
    d=table(DOC/'FIGHTS.csv')
    for r in d:
        for k in ('P_won','T_won','T_hp','P_hp','full','P_paid','T_paid','P_drink','T_drink'):r[k]=int(r[k])
        for k in ('P_ms','T_ms'):r[k]=float(r[k])
    rows=[]
    for p in ('legacy','fresh'):
        for w in ('native','v30'):
            a=[r for r in d if r['group']==p and r['backend']==w]
            z=aggregate(a,'P',8790+len(rows))
            rows.append(dict(panel=p,backend=w,**z))
    export('BACKENDS.csv',rows)
if __name__=='__main__':scope()
