from dp import *
from concurrent.futures import ProcessPoolExecutor
def trial(x):
    i,a,t,m=x
    f=K/f'pilot/{cell(i,a)}-{t}-{m}.json'
    if f.is_file():return
    z=DP('k'+str(width(a,t)))
    y=layer(z,i,a,t,m);z.close()
    gaps=[float(F(u)-F(l)) if u!='inf'else math.inf for l,u,r in y['v'].values()]
    put(f,y);print(x,y['stats'][9],y['stats'][7],round(y['wall']/1e9,3),round(y['peak']/1e6),max(gaps),now(),flush=True)
if __name__=='__main__':
    work=[(i,a,t,m)for i in (18,0,4)for a in (0,1,7,10,22)for t in (5,9)for m in (1,)]
    work+=[(i,a,t,1)for t in [3,5]for i in [7,19]for a in [0,1,7,10,22]]
    work+=[(7,0,6,1),(7,7,6,1),(7,10,6,1),(19,10,6,1)]
    with ProcessPoolExecutor(4)as workers:list(workers.map(trial,work))
