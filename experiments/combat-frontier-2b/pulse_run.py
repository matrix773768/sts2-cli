from dev_run import *
MODES='own shared pool static flat fixed plain'.split()
def settings(arm,version):
    opt=tr.rule(arm,pulse=True,width=12,limit=4,stop=8,survey=12,layers=8,hands=12,
        pilot=16,confirm=40,margin=.65,z=.45,extra=.5,prior=.20,weight=.55,win=20.,pilot_z=.9,support=.25,tol=0)
    if version=='r6all':return dict(opt,shadow=True,limit=1,survey=24,hands=24,pilot=32,minhp=0)
    if version=='r6':return opt
    if version=='r6m':return dict(opt,shadow=True,minhp=0,limit=20,stop=15)
    raise ValueError(version)
def opt(ver,m):
    return dict(rule=settings(m,ver))if m!='off'else {}
def drive(ver,n,arms,lane=0,total=1):
    bind(run,instructions=opt)('g6',ver,n,arms,lane,total)
if __name__=='__main__':drive(sys.argv[1],int(sys.argv[2]),sys.argv[3].split(','),*map(int,sys.argv[4:]))
