"""Ablate root proposal diversity and the old frozen neural offer. DEV only."""
from experiments8 import *
FOCUS=dict(PAIR,focused=True)
GUIDE=dict(FOCUS,propose=32,penalty=100.)
RECAL=dict(GUIDE,anchor=.48)
THIRD={
    'P':None,'E':PAIR,
    'F':FOCUS,'G':GUIDE,'N':RECAL,
    'Q':RECAL|dict(anchor=.78),
    'W':dict(RECAL,beam=11,width=12,samples=8,propose=44,effort=182)
}
def proposal(label,tag,n=48,skip=80):
    test(label,tag,n,THIRD,skip,rooms=['1Normal','1Elite','1Boss','2Normal','2Elite','2Boss'])
if __name__=='__main__':proposal(sys.argv[1],sys.argv[2],*map(int,sys.argv[3:]))
