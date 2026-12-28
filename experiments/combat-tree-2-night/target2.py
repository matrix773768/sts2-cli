"""Development comparisons of the same public-menu search loop."""
from laps import *
def search(w=10,d=6,group=0,cost=60000,mode=6):
    return Setup(mode,w,d,group,cost)
def grid():
    out={}
    for a,c in [('M',search()),('R',search(mode=9)),('H',search(mode=5)),('F',search(group=4)),('U',search(group=1))]:
        for b in [15000,60000,210000]:
            out[a+str(b//1000)]=replace(c,fuel=b)
    out['P']=search(3)
    out['B']=search(7)
    out['F5']=search(group=5)
    out['F6']=search(group=6)
    return out
def run():
    r=oldrows()['30210'];j=get('label/30210.gz');file='label/30210-slate.gz'
    if not (OUT/file).exists():
        with service('v6')as h:
            v=quote2(h,r,Setup(5,3,0,0,0),32,shift=j['salt'],n=get(DEV)['labels'])
        assert min(x[2]for x in v['Y'])>=0
        save(file,dict(j,run=v))
    record('v6',grid(),workers=5)
def cont():collect('laps1','v6',grid_fights(),rootset(),3,6,'tree-two-dev')
def grid_fights():
    v=grid()
    return {a:v[a]for a in ['R60','M60','F60','U60','M210','F210','B']}
def join(folder,extra=None,role='tune',room='Normal'):
    report=defaultdict(list)
    for k in [folder]+(extra or []):
        v=dataset(k)
        for r in v:
            if r['room']==room:report[r['arm']].append(r)
    for a,rows in report.items():
        assert all(t['win']for t in rows)and len(set((t['rank'],t['shift'])for t in rows))==len(rows)
    return report
def pairs(data,a,b):
    def pack(g):return {(q['rank'],q['shift']):q['paid']for q in data[g]}
    u,v=pack(a),pack(b)
    out=defaultdict(list)
    for k in u:
        if k in v:out[k[0]].append(u[k]-v[k])
    return {key:fmean(z)for key,z in out.items()}
def recap(folder='laps1',oldfolder='laps0',base='D1',room='Normal'):
    data=join(folder,[oldfolder],room=room)
    for a,u in data.items():
        g=pairs(data,base,a);v=list(g.values())
        print(a,len(v),' '.join(f'{fmean(q[k]for q in u):.3f}'for k in ['paid','pots','wall']),
         f'{fmean(v):.3f}', f'{(sum(v)-max(v))/(len(v)-1):.3f}',sum(x>0 for x in v),sum(x<0 for x in v))
def score():
    d=matrix('v6')
    stats(d)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
