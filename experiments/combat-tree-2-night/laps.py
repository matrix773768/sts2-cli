"""Matched continuous fights. Label tapes stay in a different domain."""
from devrun import *
import math
OLDLIVE=['G1','W0','D1','C640']
def trials():
    return {**{k:handle(k)for k in ['P3','P51']},
        'C':Setup(fuel=60000),'R':Setup(mode=2,fuel=60000),
        'H':Setup(5,10,5,0,60000),'HS':Setup(5,10,5,0,210000),
        'G':Setup(5,10,5,1,60000),'GS':Setup(5,10,5,1,210000)}
def timing_old(og,sh,r,name,salt):
    h=og if name=='G1'else sh
    cpu0=cpu(h)
    z=(policy(None,h,r,name,salt)if name=='G1'else thin(h,r,name,salt)if name=='W0'else battle_full(h,r,name,salt))
    z['cpu']=cpu(h)-cpu0
    return z
def keep(file,value):
    if (OUT/file).exists():assert get(file)==value
    else:save(file,value)
def collect(folder,tag,grid,items,how,workers,stream,oldarms=(),prefix=0,skip=0,preheat=None,side=None):
    labels=list(oldarms)+list(grid)
    assert len(labels)==len(set(labels))
    keep(folder+'/lock.json',dict(grid={a:asdict(c)for a,c in grid.items()},old=list(oldarms),
        ids=[r['key']for r in items],roles=[[r['rank'],r['room']]for r in items],
        tag=tag,exe=pin(executable(tag)),orig=pin(executable(OLD)),sh=pin(executable(Z/'shareTree')),
        how=how,stream=stream,prefix=prefix,skip=skip))
    todo=[]
    for q in range(skip,skip+how):
        for ix,r in enumerate(items):
            if not(OUT/folder/(r['rank']+'-'+str(q)+'.gz')).exists():todo.append((ix,q,r))
    iterator=iter(todo)
    def work(i):
        with service(tag)as h,ExitStack()as stack:
            og=stack.enter_context(service(OLD))if oldarms else None
            sh=stack.enter_context(service(Z/'shareTree'))if oldarms else None
            def fire(r,a,salt):
                if a in oldarms:return timing_old(og,sh,r,a,salt)
                if side:return side(h,r,a,salt,grid[a])
                return expense(h,r,grid[a],salt)
            if preheat:
                for a in labels:fire(preheat,a,97731204)
            for ix,q,r in iterator:
                x=r['rank'];path=f'{folder}/{x}-{q}.gz'
                guard();salt=number(stream,r['key'],q+prefix)
                shift=(ix+q+prefix)%len(labels)
                order=labels[shift:]+labels[:shift]
                b={}
                for a in order:
                    try:b[a]=fire(r,a,salt)
                    except BaseException as e:
                        save(f'errors/{folder}/{x}-{q}-{a}.gz',dict(partial=b,rank=x,salt=salt,arm=a,message=repr(e)))
                        raise
                    assert b[a]['salt']==salt
                save(path,dict(key=r['key'],salt=salt,order=order,runs=b))
                print(folder,x,q,[b[a]['paid'] if b[a]['won']else -1 for a in labels],round(sum(q['wall']for q in b.values())/1e9,2),flush=True)
    with ThreadPoolExecutor(workers)as pool:list(pool.map(work,range(workers)))
def sanity():
    grid=trials()
    collect('shake','v5',grid,rootset(CASES[:2]),1,1,'trial-warm',OLDLIVE)
def tune():
    collect('laps0','v5',trials(),rootset(),3,6,'tree-two-dev',OLDLIVE)
def dataset(folder,n=None):
    spec=get(folder+'/lock.json');rows=[];arms=spec['old']+list(spec['grid'])
    for i,(x,room)in enumerate(spec['roles']):
        for j in range(spec['skip'],spec['skip']+(n or spec['how'])):
            y=get(f'{folder}/{x}-{j}.gz')
            assert spec['ids'][i]==y['key'] and set(arms)==set(y['runs'])
            assert number(spec['stream'],y['key'],j+spec['prefix'])==y['salt']
            for a in arms:
                v=y['runs'][a]
                steps=v['steps']
                row=dict(rank=x,room=room,key=y['key'],shift=j,arm=a,paid=v['paid'],win=v['won'],n=len(steps),
                    cpu=v['cpu']/1e6,wall=v['wall']/1e6,core=v['ns']/1e6,
                    pots=sum(w in (82,84,85,86,87,92,94,95,96,97,118,119)for d in steps for w in d[3].to_bytes(d[4],'little')),
                    word=steps[0][3],len=steps[0][4])
                rows.append(row)
    return rows
def overview(folder,room='Normal'):
    g=dataset(folder);ts=defaultdict(list)
    for r in g:
        if r['room']==room:ts[r['arm']].append(r)
    for a,rs in ts.items():
        assert all(r['win']for r in rs)
        print(a,len(rs),' '.join(f'{fmean(q[k]for q in rs):.3f}'for k in ['paid','pots','n','wall']),round(max(r['wall']for r in rs)))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
