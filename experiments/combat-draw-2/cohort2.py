"""Independent processes under the owning Windows Job. Never benchmark clocks in parallel."""
from points_d2 import *
TAG='e1'
PLANS={
 'half':(1285,'H'),'cap':(2309,'H'),'local':(6415,'H'),'half_open':(5391,'H'),
 'local_shift':(6927,'H'),'half_shift':(5903,'H'), 'control':(0,'H'),
 'share':(256,'H'), 'shift':(512,'H'), 'split':(271,'H'), 'pair':(303,'H'),
 'pair_shift':(815,'H'), 'mroot':(64,'M'),'mfocus':(8,'M'),
 'prices':(0,'MH'),'reload':(0,'MH')
}
def partition(names,fn,slots=3):
    cmd=[sys.executable,'-B','-u','-X','utf8',str(Path(sys.argv[0]).resolve())]
    active=[]
    for name in list(names)+[None]:
        if name is None or len(active)>=slots:
            while active:
                time.sleep(.2)
                done=[p for p in active if p.poll()!=None]
                for p in done:
                    assert p.returncode==0,p.args
                    active.remove(p)
                if done and name is not None:break
        if name is not None:
            active.append(subprocess.Popen(cmd+fn(name)))
def cohort(group,tag,variant,count='0',price='0'):
    bits,arms=PLANS[variant]
    single(group,tag,variant,int(count),bits,4,arms,prices=int(price))
if __name__=='__main__':
    if sys.argv[1]=='one':cohort(*sys.argv[2:])
    else:
        guard(True);verify_sources()
        group,tag,variants,limit,price=sys.argv[1:]
        partition(variants.split(','),lambda v:['one',group,tag,v,limit,price if v=='prices'else'0'])
