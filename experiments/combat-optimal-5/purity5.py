"""Four Purity residuals, using the unchanged cross version."""
from jointlast5 import *
def solve(k):
    activate()
    f=w.context(k,'Purity');name=w.name(k,'Purity')
    h=5 if k in ('BodySlam','Spite')else 6
    for t in (h+1,h+2,h+3,h+4):
        if left()<2610:return
        if reach5.width5(Cross(f),t,0)not in (8,16):return
        assert reach5.ram()[1]>7600000000
        q=reach5.layer(name,f,0,t,'purity',121000000,'purity','ly2',3380000)
        if q['status']not in ('lower','feasible','interval')or q['solve']['nodes']>85200000:return
if __name__=='__main__':solve(sys.argv[1])
