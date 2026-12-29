"""Held common-state evaluation. Only the price book receives fresh audit ticket identifiers."""
from cohort2 import *
from freeze_d2 import lock,DIAG,TICKETS,TAG,HELD,analyze,summary
def evaluate(c):
    lock()
    flags,arms,budget=DIAG[c]
    single('confirm',TAG,c,0,flags,4,arms,prices=TICKETS if c=='prices'else 0,H_BUDGET=budget)
def pool():
    lock()
    partition(['prices','b','test','shift','changed','fixed','share','focus'],lambda v:['one',v])
    summary(analyze('confirm',HELD,TICKETS))
if __name__=='__main__':
    if sys.argv[1]=='one':evaluate(sys.argv[2])
    else:pool()
