"""Forward payments and complete policy rollouts on existing oracle roots."""
from debit import *
from more2 import selections
def trials():
    t=selections(); ids=['shared','light','extra','trigger','trigger_dp']
    evalset('arbor','v28a',{a:t[a]for a in ids},['30210','5777'],1)
    closeout('arbor')
if __name__=='__main__':trials()
