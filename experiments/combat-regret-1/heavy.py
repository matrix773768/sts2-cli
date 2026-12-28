"""Large tier cost calibration. Inputs always come from previously declared development worlds."""
from panel import *
from measure import point
BASIC=[(1200,0),(10000,1),(40000,2),(160000,3)]
MILLION=BASIC+[(410000,2),(1000000,4)]
GIANT=MILLION+[(2150000,2),(4000000,3),(6800000,4),(10000000,5)]
def calibrate(tag,stage):
    pins();pop=rows('dev');at=elapsed()
    choose=list(range(0,24,3))if stage=='m'else [0,6]
    def work(w,items):
        with serve(tag)as p:
            for i in items:
                x,q=read('dev',i)
                z=solve(p,pop[i],q[0],MILLION if stage=='m'else GIANT,1,2400,1200000 if stage=='m'else 1950000)
                save(f'heavy/{tag}-{stage}-{i}.gz',z)
                for j in ([3,5]if stage=='m'else [5,7,9]):
                    a=point(q[0],z,j)
                    print(i,j,a['calls'],a['states'],a['L']/Q,a['U']/Q if a['U']!=INF else '-',round(a['elapsed']),round(elapsed()-at))
    schedule(choose,3 if stage=='m'else 1,work)
if __name__=='__main__':calibrate(*sys.argv[1:])
