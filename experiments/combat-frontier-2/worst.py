"""Independent full-state lower-DP diagnostics are excluded from online speed."""
from transfer import *
def benchcase(i,a):
    path=namepath('ref_diag','eval',i,a)
    d=24 if i==4 else 26
    text=execute('dev2','eval',i,a,d,12,0,'F21',path)
    values=[r for r in csv.reader(text.splitlines())if r[0]=='VALUE']
    ref_rows=roots(i,a)
    assert len(values)==len(ref_rows)
    delta=max(abs(float(y[5])-float(F(x['lower'])))for x,y in zip(ref_rows,values))
    mean=statistics.mean(float(y[6])-float(y[5])for y in values)
    record=read(path.with_suffix('.run'))
    print('reference',i,a,round(record['elapsed'],2),round(record['peak']/1e6),round(mean,6),round(delta,10),flush=True)
    return delta
def run():
    for i,a in sorted(grid,key=lambda p:(p[0]==4,p[1],p[0])):
        while ram()<9e9:
            ready()
            time.sleep(12)
        benchcase(i,a)
def report():
    details=[];reg=[]
    fields='enemy hp phase force weak shield vuln spent hand bag e block turn p selected opt paid output quote Q V menu mode'.split()
    for i,a in grid:
        p=namepath('ref_diag','eval',i,a)
        raw=p.read_text('utf8')
        assert digest(p)==read(p.with_suffix('.run'))['sha']
        t=iter(roots(i,a));start=next(t)
        for kind,*y in csv.reader(raw.splitlines()):
            if kind in ('WORST','WEIGHT'):
                v=dict(zip(fields,y,strict=True))
                gap=float(v['Q'])-float(v['V'])
                details.append(dict(i=i,a=a,root=start['root'],criterion=kind,**v,gap=gap,contribution=gap*float(v['p'])))
            if kind=='VALUE':
                assert start['root'].split('.')[1]==y[0]
                true=float(F(start['lower']))
                assert abs(float(y[5])-float(y[4])-float(y[6])-float(y[7]))<1e-7
                reg.append(dict(i=i,a=a,root=start['root'],d=y[1],diff=float(y[4])-true,lower=y[4],J=y[5],miss=y[6],rank=y[7],left=y[8],visited=y[9],wrong_visits=y[10]))
                start=next(t,None)
        assert start==None
    save(D/'REFERENCE.csv',reg);save(D/'WORST.csv',details)
    print(len(reg),max(abs(x['diff'])for x in reg),max(float(x['left'])for x in reg))
if __name__=='__main__':
    if len(sys.argv)>1:globals()[sys.argv[1]]()
    else:run();report()
