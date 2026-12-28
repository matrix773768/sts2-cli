"""Probe the content of incremental proposals, with an equal cap control."""
from target2 import *
from inspect2 import code
def arms():
    return {f'{k}{b}':search(mode=a,cost=b*1000,group=4)
        for b in [60,210] for k,a in [('Seq',7),('Feed',8)]}
def shoot(grid,label,folder,role,n=5):
    keep(folder+'/spec.json',dict(exe=pin(executable(label)),tag=label,grid={k:asdict(c)for k,c in grid.items()},role=role))
    def work(slot,j,r):
        k=r['rank']
        with service(label)as h:
            for a,c in grid.items():
                dest=f'{folder}/{k}-{a}.gz'
                if (OUT/dest).exists():continue
                v=quote2(h,r,c,33);d=decode(v);m=v['V'][0][-1]
                changes=[]
                prev=v['U'][0]
                for idx,u in enumerate(v['U']):
                    if u[6]!=prev[6]or u[0]==0 or len(u)!=len(prev):
                        changes.append([idx,u])
                    prev=u
                v['track']=changes;v['transactions']=len(v.pop('U'))
                if d['m']>m:
                    assert m+v['V'][0][7]==d['m']
                    t=get('label/'+k+'.gz')
                    w=quote2(h,r,c,n=get(DEV)['labels'],shift=t['salt'])
                    assert v['F']==w['F']
                    y=ys(w)
                    assert min(min(t)for t in y)>=0
                    v['Y']=w['Y']
                save(dest,v)
                if d['j']>=m:print('extra picked',k,a,d['j'],m,code(v['F'][d['j']]),flush=True)
    parallel(enumerate(rootset(role)),n,work)
def run():shoot(arms(),'v7','outreach','tune')
def cont():collect('laps2','v7',arms(),rootset(),3,6,'tree-two-dev')
def numbers(folder='outreach',role='tune'):
    data=[];raw=[]
    for r in rootset(role):
        k=r['rank']
        for a in get(folder+'/spec.json')['grid']:
            v=get(f'{folder}/{k}-{a}.gz');d=decode(v)
            m=v['V'][0][-1]
            y=[fmean(q)for q in ys(v)]if 'Y'in v else assess(k,v)
            assert len(y)==len(v['F'])
            low=min(y[:m]);best=min(y);j=d['j']
            win=min(range(m),key=lambda i:v['F'][i][-1])
            s=v['V'][0]
            data.append(dict(arm=a,rank=k,room=r['room'],n=m,extra=len(y)-m,found=low-best,
                change=int(j>=m),improve=y[win]-y[j],Y=y[j],best=best,regret=y[j]-best,word=d['word'],length=d['length'],
                ns=d['total'],fuel=decode(v)['extra_fuel'],issue=d['issue'],offered=s[6],examples=s[8],pool_edges=s[9],calls=d['calls'],edges=d['edges']))
            for b in range(m,len(y)):
                q=v['F'][b]
                raw.append(dict(rank=k,arm=a,i=b,picked=int(b==j),delta=y[b]-low,
                        path=' '.join(map(str,code(q))),paid=q[4],base=q[8]/1e9,v=q[-1]/1e9,Y=y[b]))
    for a in get(folder+'/spec.json')['grid']:
        g=[r for r in data if r['arm']==a and r['room']=='Normal']
        print(a,len(g),*[round(sum(q[k]for q in g),3)for k in 'extra found change improve Y regret'.split()])
    return data,raw
def show():
    x,y=numbers()
    table('OUTREACH.csv',x)
    if y:table('EXTRAS.csv',y)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
