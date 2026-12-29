"""Predeclared ablations for the mechanism-limited development policy only."""
from bench8 import *
FAST=dict(SCOUT,turns=3,reopen=0,samples=9)
TRIAL1={
    'A':FAST,
    'B':FAST|dict(blend=.72,penalty=60.,turns=2,samples=5),
    'C':FAST|dict(blend=.4,penalty=48.,turns=2,samples=5),
    'D':FAST|dict(turns=10,extend=10,samples=6),
    'I':FAST|dict(width=12,beam=9,effort=140,samples=7,pot=.44,weight=1.35),
    'K':FAST|dict(turns=4,samples=6,reopen=1,inner=28,pot=.55,weight=1.25),
}
def pricing(label,tag,n):
    test(label,tag,n,TRIAL1,0,rooms=['1Normal','1Elite','1Boss','2Normal','2Elite','2Boss'])
COMMON=dict(FAST,share=1,samples=10,width=10,effort=125,beam=7,pot=.58,inner=15,reopen=1,tactic=2)
PAIR=COMMON|dict(turns=2,extend=4,event=3)
TRIAL2={
    'U':COMMON,
    'E':PAIR,
    'R':PAIR|dict(event=4),
    'J':PAIR|dict(hinge=True,extend=5),
    'A':COMMON|dict(event=1,turns=2,extend=5,short=4),
    'P':None
}
def window(label,tag,n):
    test(label,tag,n,TRIAL2,32,rooms=['1Normal','1Elite','1Boss','2Normal','2Elite','2Boss'])
if __name__=='__main__':globals()[sys.argv[1]](sys.argv[2],sys.argv[3],int(sys.argv[4]))
