from quote4 import *
from duet4 import *
import gc
def proof(i,a):return K/f'cert/{cell(i,a)}.gz'
def records(i,a):return K/f'gap/{cell(i,a)}.gz'
def trace(i,a,t,z,expected,lab):
    st=tick(z.p);dec={};deal={};starts={};edges=0
    def visit(t,g,b,h=None,e=3,d=0):
        nonlocal edges
        assert t>0
        if h is None:
            if (t,g,b)not in deal:
                opts,n=draws(a,g[-1],b)
                deal[t,g,b]=sum(visit(t,g,r,u)*w for u,r,w in opts)/n
            return deal[t,g,b]
        key=(t,g,b,h,e,d)
        if key in dec:return F(dec[key][-1])
        lo,u,_,path,c,*_=z.call(0,a,t,g,b,h,e,d)
        assert u!='inf'and F(lo)<=F(u)
        p,x,n,j=boundary(a,g,h,b,e,d,path)
        assert j==len(path)and p==c and(not x or sum(r[-1]for r in x)==n)
        edges+=len(x)
        y=c+sum((w*visit(t-dt,v,b2,h2,e2,d2)for dt,v,b2,h2,e2,d2,w in x),F(0))/n
        assert F(u)==y
        dec[key]=(path,c,u)
        return y
    for g in roots(i):
        u=expected[rid(g)][1]
        if u=='inf':continue
        assert visit(t,g,deck(a))==F(u)
        starts[rid(g)]=u
    cost=elapsed(st,z.p);plays=[]
    for s,j,k,h in read(K/'design.json')['witness']:
        if j!=i or k not in starts:continue
        n=seed(s,i,a)
        v,tape,parts=execute(lab,i,a,n,lambda *args:dec[args],t)
        c=Counter();g,l,H=replay(n,v,c)
        assert rid(g)==k and (c['death']or c['win']and l==sum(q[1]for q in parts))
        assert lab(seed=n,init=True,actions=tape)==v
        plays.append(dict(seed=n,k=k,tape=tape,parts=parts,c=c,loss=l,digest=sha(raw(v))))
    assert len(plays)==len(starts)
    return dict(i=i,a=a,t=t,roots=starts,graph=[k+v for k,v in dec.items()],deals=len(deal),edges=edges,cost=cost,witness=plays)
def labels(i,a,t,z,lab):
    start=tick(z.p);q={};rows=[];cnt=Counter()
    for s,j,k,h in read(K/'design.json')['paired']:
        if i!=j:continue
        data=read(dst(s,i,a))
        check=read(dst(s,i,a,'cold'))
        for arm in 'PW':
            x=data[arm];w=x['w'];n=seed(s,i,a)
            assert check[arm][:3]==[x['digest'],x['history'],x['loss']]
            f=lab(seed=n,init=True,actions=w['tape']);c=Counter()
            g,loss,hist=replay(n,f,c);assert sha(raw(f))==x['digest']and sha(raw(hist))==x['history']
            turn=1;after=False;seen=[];by={p['step']:p for p in w['log']}
            for off,st,act,pay in hist:
                r=max(1,t-turn+1)
                if r not in q:q[r]=Query(i,a,r,z,0)
                p=q[r].row(w,f,off,st,act,pay,by)
                p.update(turn=turn,after=after,indices=w['tape'][off:off+len(act)])
                cnt[p['hit']]+=1
                if not p['resolved']:cnt['interval']+=1
                seen.append(p);after=act[-1]!='E';turn+=not after
            rows.append(dict(arm=arm,s=s,k=k,n=n,digest=x['digest'],loss=loss,win=x['win'],log=seen))
    for y in q.values():y.close()
    return dict(a=a,i=i,t=t,cost=elapsed(start,z.p),counts=cnt,rows=rows)
def certify(i,a):
    f=proof(i,a);g=records(i,a);need=a in g2 and not g.exists()
    if f.exists()and not need:return
    folder=curve(i,a)
    if not (folder/'stop.json').exists():return
    guard(10e9)
    r=loadpath(i,a)[-1];t=r['t'];lab=Lab()
    z=DP('k'+str(width(a,t)));result=layer(z,i,a,t)
    assert all(result['v'][k][:2]==v[:2]for k,v in r['v'].items())
    if not f.exists():
        doc=trace(i,a,t,z,r['v'],lab)
        put(f,dict(doc,regenerated=result,parent=sha(raw(r))))
        print('cert',cell(i,a),t,len(doc['graph']),doc['deals'],len(doc['witness']),sum(y['c'].get('death',0)for y in doc['witness']),now(),flush=True)
        del doc;gc.collect()
    if need:
        p=labels(i,a,t,z,lab);put(g,p)
        print('visits',cell(i,a),p['counts'],now(),flush=True)
    lab.close();z.close();gc.collect()
if __name__=='__main__':
    for x in sys.argv[1:]:
        if ','in x:certify(*map(int,x.split(',')))
        else:
            for i,a in cases():
                if i==int(x):certify(i,a)
