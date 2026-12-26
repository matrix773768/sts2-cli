"""Cold reader: physical trace and billing from raw shards, without the pair controller."""
from ctx import *
from audit5 import commitment
def clean(o):
    if isinstance(o,dict):return {k:clean(v)for k,v in o.items() if k not in ('ns','elapsed','first','bill')}
    return list(map(clean,o)) if isinstance(o,list) else o
def rebuild(lab,x,k,s,i,a):
    n=2048*s+32*a+i
    assert (x['i'],x['a'],x['n'],x['arm'])==(i,a,n,k)
    u=x['before'];v=x['after']
    wall,host1,solver,env=[b-a for a,b in zip(u,v,strict=True)]
    assert min(host1,solver,env)>=0 and 0<x['first']<=wall==x['wall']
    assert env==x['env'] and host1+solver+x['extra']==x['cpu']
    assert max(x['peak'])<4e9
    tape=x['tape']
    frames=lab(seed=n,init=True,actions=tape)
    assert [q['index']for q in frames[1:]]==tape and len(tape)<=180
    assert all(0<=k<len(f['menu']) for k,f in zip(tape,frames[:-1],strict=True))
    fingerprints=[sha(raw(z))for z in frames]
    assert fingerprints==x['frames'] and fingerprints[0]==x['init'] and sha(raw(frames))==x['digest']
    bills=[f['paid']for f in frames[1:]]
    assert bills==x['paid']
    hp=sum(max(0,a-b)for v in bills for a,b in v)
    ctr=Counter()
    root,loss,h=replay(n,frames,ctr)
    assert ctr==x['c']and rid(root)==x['root'] and sha(raw(h))==x['history']
    assert loss==hp==x['loss'] and 0<=loss<=64
    assert 'board'not in frames[-1] and frames[-1]['settled']==(70-loss if loss<64 else 0)
    rec=x['record']
    commitment(a,h,rec)
    segments=[];budgets=[];interrupt=0
    depth=5 if i!=0 and a in (4,10,22)else 6
    for j,p in enumerate(rec['parts']):
        prev=p['previous'];tries=p['tries']
        if prev:assert prev['work']==100000 and prev['visits']<=100001
        if tries:
            assert (tries[0]['t'],tries[0]['work'])==(depth,2000000)
            for ix,t in enumerate(tries):
                assert t['path'] or (t['work']<t['visits'] or t['states']>650000 or t['menus']>120000)
                if ix:
                    assert not tries[ix-1]['path'] and t['work']==(5000 if t['t']==1 else 2000 if t['t']==2 else 300000)
                interrupt+=int(not t['path'])
        elif not prev or prev['t']<depth:
            raise ValueError('unexplained skipped horizon or timeout')
        budgets.append(clean({key:p[key]for key in ('previous','tries','t','status')}))
        if not rec['fallback']:
            step0,state,seq,paid=h[j]
            _,targets,den,size=boundary(a,*state,seq)
            if j+1<len(h):
                y=targets[p['branch']]
                g,hh,b,e,d=h[j+1][1]
                assert y[1]==g and (e,d)==y[4:6]
                if y[0]:
                    weights,d0=draws(a,g[-1],y[2])
                    [mass]=[v for u,r,v in weights if u==hh and r==b]
                    assert 0<mass<=d0
                else:
                    assert y[2:4]==(b,hh)
                    mass=d0=1
                detail=(p['branch'],p['weight'],den,mass,d0)
            else:
                assert 'branch'not in p and step0+size==len(tape)
                detail=None
            segments.append([step0,state,seq,paid,detail])
    return dict(init=fingerprints[0],trace=sha(raw([tape,fingerprints,bills,segments])),
        budget=sha(raw([rec['work'],budgets])),loss=loss,dead=int(loss==64),fallback=int(rec['fallback']),
        cpu_ms=x['cpu']/1e6,wall_ms=wall/1e6,env_ms=env/1e6,host_ms=host1/1e6,plan_ms=solver/1e6,
        peak=x['peak'],steps=len(tape),visits=rec['work'],segments=len(segments),interrupt=interrupt,hp=list(root[1:3]))
def batch(name,j,n):
    root=M/name;cfg=read(root/'start.json');info=read(root/'done.json')
    plan=read(M/cfg['plan']);reverse=cfg['reverse']
    if cfg['official']:
        assert cfg['freeze']==hashfile(M/'freeze.json')and hashfile(M/cfg['plan'])==frozen()['controlled_plan']['hash']
    assert info['start']==hashfile(root/'start.json')and len(plan)==len(info['shards'])
    lab=Lab();out=[]
    for idx in range(j,len(plan),n):
        path=root/f'{idx:04}.gz'
        assert hashfile(path)==info['shards'][idx]
        shard=read(path);c=plan[idx]
        assert c==shard['cluster'] and cfg['freeze']==shard['lock']
        order='MG' if (idx%2)^reverse else 'GM'
        s,i=c['master'],c['i']
        for a,pair in zip(c['decks'][::-1]if reverse else c['decks'],shard['logs'],strict=True):
            assert pair[0]['after'][0]<=pair[1]['before'][0]
            z={k:rebuild(lab,x,k,s,i,a)for k,x in zip(order,pair,strict=True)}
            assert z['G']['init']==z['M']['init'] and z['G']['hp']==z['M']['hp']
            h0,h1=z['G']['hp']
            if cfg['official']:assert [h0,h1]==c['hp']
            out.append(dict(idx=idx,i=i,a=a,hp0=h0,hp1=h1,master=s,order=order,**z))
    lab.close();put1(f'read/{name}/{j}.gz',out)
def review(name,n):
    sec=groupwork(__file__,[(name,j,n)for j in range(n)])
    parts=[M/f'read/{name}/{j}.gz' for j in range(n)]
    data=[u for p in parts for u in read(p)]
    keys=set()
    for q in data:
        k=(q['master'],q['a'])
        assert k not in keys;keys.add(k)
    result=dict(at=now(),parts=[hashfile(p)for p in parts],pairs=len(data),elapsed=sec,
                diff={k:sum(q['G'][k]!=q['M'][k]for q in data) for k in ['trace','budget','visits','loss']})
    put1(f'read/{name}/done.json',result)
    print(name,len(data),result['diff'],sec,flush=True)
if __name__=='__main__':
    name,*args=sys.argv[1:]
    if len(args)==1:review(name,int(args[0]))
    else:batch(name,*map(int,args))
