"""Timing is on paired trajectories. Scoring is separate exhaustive evaluation."""
from transfer import *
order=','.join(m+'@'+str(h) for h,methods in arms for m in methods.split(','))
def measure(tag,n,methods=order):
    ready()
    items=[]
    for i,a in grid:
        path=namepath(tag,'time',i,a)
        z=execute('meter','bench',i,a,26,0,n,methods,path)
        x=list(csv.reader(z.splitlines()))
        assert len(x)==n*2*len(roots(i,a))*len(methods.split(','))
        for r in x:
            assert r[0]=='TIME'and len(r)==20
        rec=read(path.with_suffix('.run'))
        print(i,a,len(x),round(rec['elapsed'],3),round(rec['peak']/1e6,1),flush=True)
        for method in methods.split(','):
            m,h=method.split('@')
            u=[r for r in x if r[5:7]==[m,h]]
            assert len(u)==n*2*len(roots(i,a))
            val=lambda j:statistics.mean(int(r[j])for r in u)
            st=dict(i=i,a=a,m=m,h=h,N=len(u),batch_peak=rec['peak'])
            st.update({s:val(j)/1e6 for j,s in enumerate(['setup','opening','picks','actor','env','total','cpu'],7)})
            st.update(decisions=val(14),quotes=val(15),turns=val(18),segments=val(19),
                p95_ms=statistics.quantiles([int(r[10])/1e6 for r in u],n=20,method='inclusive')[-1])
            items.append(st)
    save(W/(tag+'-times.csv'),items)
if __name__=='__main__':measure(sys.argv[1],int(sys.argv[2]),*(sys.argv[3:]))
