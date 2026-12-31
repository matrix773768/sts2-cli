from trial import *
def pair(j,exe):
    i,a=j
    modes='C21,F21,C33,F33,F31,F20'
    path=lambda op:namepath(exe,op,i,a)
    n=18 if i<5 else 28
    raw=execute(exe,'bench',i,a,n,12,8,modes,path('bench'))
    times={m:statistics.mean(int(v[8])*1e-6 for v in csv.reader(raw.splitlines())if v[3]==m) for m in modes.split(',')}
    raw=execute(exe,'flow',i,a,n,12,1,modes,path('flow'))
    rs=scores(raw,i,a)
    for v in rs:v.update(ms_live=times[v['name']])
    steps=[v for v in csv.reader(raw.splitlines())if v[0]=='STEP']
    for k in ('21','33'):
        s,t=[[q for q in steps if q[1]==m+k]for m in ('C','F')]
        assert all(x[2:-1]==y[2:-1] and abs(float(x[-1])-float(y[-1]))<1e-8 for x,y in zip(s,t,strict=True)),j
        left,right=[r for r in rs if r['name'][1:]==k]
        assert abs(left['J']-right['J'])<1e-10 and left['states']==right['states'],j
    print(i,a,'ms',*(round(x,2)for x in times.values()),flush=True)
    return rs
def run(exe):
    with ThreadPoolExecutor(2)as p:
        result=list(itertools.chain.from_iterable(p.map(lambda z:pair(z,exe),dev)))
        save(W/f'{exe}-parity.csv',result)
if __name__=='__main__':run(sys.argv[1])
