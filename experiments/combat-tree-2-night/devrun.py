from bench2 import *
def current():
    t={k:replace(handle(k),safety=20000)for k in ['D0','D1','MU','P1','P3','P5','P51']}
    for a in 'CGR':
        for b in (15000,60000,240000):
            t[a+str(b//1000)]=replace(handle(a),fuel=b)
    return t
def record(tag,grid,role='tune',workers=5,legacy=False,variant=None):
    cases=rootset(role)
    home='matrix/'+(variant or tag)
    config=dict(tag=tag,hash=pin(executable(tag)),grid={k:asdict(c)for k,c in grid.items()})
    spec=home+'/spec.json'
    if not (OUT/spec).exists():save(spec,config)
    assert get(spec)==config
    arms=list(grid)+(['W0','A','C640']if legacy else [])
    def worker(i):
        with service(tag)as h,ExitStack()as stack:
            if legacy:oldh=stack.enter_context(service(Z/'shareTree'))
            for j,r in list(enumerate(cases))[i::workers]:
                guard()
                x=r['rank'];t=j%len(arms)
                vset={}
                for a in arms[t:]+arms[:t]:
                    path=f'{home}/{x}-{a}.gz'
                    if (OUT/path).exists():v=get(path)
                    else:
                        if a in grid:v=quote2(h,r,grid[a])
                        else:
                            st=now();v=partial(oldh,r,'W0') if a=='W0' else branch(oldh,r,'D1' if a=='A'else a)
                            v.pop('O',None);v['wall']=now()-st
                        save(path,v)
                    vset[a]=v
                if legacy:
                    for a,b in [('D1','A'),('MU','W0')]:
                        p=vset[a];q=vset[b]
                        if not q['D'][0][28] and not p['D'][0][28]:assert p['F']==q['F'],(x,a,p['F'][:2],q['F'][:2])
                print(j,x,sum(w['D'][0][10]for w in vset.values())//10**6,flush=True)
    with ThreadPoolExecutor(workers)as pool:list(pool.map(worker,range(workers)))
def matrix(variant,role='tune',legacy=False):
    home='matrix/'+variant
    arms=list(get(home+'/spec.json')['grid'])+(['W0','A','C640']if legacy else [])
    data=defaultdict(list)
    for r in rootset(role):
        x=r['rank']
        for a in arms:
            v=get(f'{home}/{x}-{a}.gz')
            z=dict(zip(NF,v['D'][0]));k=z['j']
            p=assess(x,v);q=[f[-1]/1e9 for f in v['F']]
            ties=sorted(range(len(q)),key=q.__getitem__)
            other=ties[1]if len(q)>1 else k
            t=dict(arm=a,rank=x,room=r['room'],enemy=r['enemy'],j=k,m=len(q),ns=z['total'],wall=v['wall'],
                   continuation=p[k],short=p[k]-min(p),lo=min(p),q=q[k],mae=abs(q[k]-p[k]),
                   gap=q[other]-q[k],p_gap=p[other]-p[k],calls=z['calls'],edges=z['edges'],work=z['work'],
                   exact=z['exact'],stop=z['issue'],depth=z['finished'],raw=z['raw'])
            if 'M'in v:
                u=dist2(v)
                t.update(**{b:u[b]for b in 'reach1 reach2 reach3 reach4 reach5 turns events heavy attack shuffle phase'.split()},
                    terminal=sum(u['term'+str(j)]for j in range(9)),grouped=sum(u['group'+str(j)]for j in range(9)),
                    d2_other=dist2(v,other)['reach2'],fuel=decode(v)['extra_fuel'])
            data[a].append(t)
    return data
def stats(data,room='Normal'):
    for a,rows in data.items():
        rs=[r for r in rows if r['room']==room]
        avg=lambda k,b=1:fmean(r.get(k,0)for r in rs)/b
        print(a,len(rs),' '.join(f'{avg(k,b):.3f}'for k,b in [('ns',1e6),('short',1),('mae',1),('reach2',.01),('reach3',.01),('terminal',.01),('grouped',.01)]),dict(Counter(r['stop']for r in rs)))
def pilot():record('v1',current(),legacy=True)

def runv3():
    grid={k:v for k,v in current().items()if k not in ['D0','D1','MU']}
    grid['D2p']=Setup(0,3,2,0,720000)
    record('v3',grid,workers=5)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
