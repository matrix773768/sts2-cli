from applications import *
from concurrent.futures import ThreadPoolExecutor
def one(args):
    i,a=args
    ready()
    f=W/f'app-{i}-{a}'
    if all((W/f'app-{i}-{a}-{hp}.audit').exists()for hp in health(i,a).split(',')):return
    t0=time.perf_counter()
    out=f.with_suffix('.log')
    with out.open('ab') as h:
        h.write((now()+'\n').encode());h.flush()
        y=subprocess.run([sys.executable,'-B',E/'tflow.py','app',str(i),str(a)],stdout=h,stderr=-2)
        if y.returncode==0:
            y=subprocess.run([sys.executable,'-B',E/'review_t.py','app',str(i),str(a),*health(i,a).split(',')],stdout=h,stderr=-2)
    print(i,a,'return',y.returncode,round(time.perf_counter()-t0,1),flush=True)
    return y.returncode
def order(n):
    assert (D/'LOCK-APP.json').exists()and (D/'OLDP.csv').exists()
    work=[(i,a)for a in [7,6,1,0,3,4,12,9,10] for i in zones]
    assert set(work)==set(itertools.product(zones,decks))
    with ThreadPoolExecutor(n) as p:
        results=list(p.map(one,work))
    assert not any(results)
if __name__=='__main__':order(int(sys.argv[1]))
