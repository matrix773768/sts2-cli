"""Execute the same cost model on separate conditional pilot and confirmation grids."""
from suffix_run import *
TAG='g8'
def rule8(v,m):
    if v=='r8all':return dict(defrule('r7all',m),hands=0,scale=75)
    if v=='r8':
        return dict(defrule('r7',m),limit=3,probes=6,pilot=18,survey=12,hands=0,confirm=48,
            scale=75,margin=.45,prior=.15,extra=.2,z=.48,win=22.,support=.1,tol=0)
    raise ValueError(v)
def drive(v,n,arms,lane=0,total=1,rule=rule8,tag=TAG):
    runner=bind(batch,TAG=tag,defrule=rule,play_one=bind(play_one,TAG=tag))
    runner(v,n,arms,lane,total)
if __name__=='__main__':drive(sys.argv[1],int(sys.argv[2]),sys.argv[3].split(','),*map(int,sys.argv[4:]))
