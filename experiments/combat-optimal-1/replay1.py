from audit import *
from bridge import Solver
from metrics import *
OUT=K/'results'
class Buffered(Lab):
    def __init__(self):
        self.p=subprocess.Popen([native(),'lab'],stdin=-1,stdout=-1)
    def __call__(self,**kw):
        self.p.stdin.write(raw(kw)+b'\n');self.p.stdin.flush()
        return orjson.loads(self.p.stdout.readline())
def indexed(g,slots,e=3):
    m=[]
    for j,v in enumerate(slots):
        if v==1 and e:m.append(('D',j))
        if v in (0,2) and e>=1+(v==2):
            for k,hp in enumerate(g[1]):
                if hp:m.append((LET[v]+str(k),j))
    return m+[('E',None)]
def segments(g,slots,e=3):
    for idx,(a,j)in enumerate(indexed(g,slots,e)):
        if a=='E':yield (idx,);continue
        y,k,_,_=hit(g,e,0,a)
        if not any(y[1]):yield (idx,)
        else:
            for v in segments(y,slots[:j]+slots[j+1:],k):yield (idx,)+v
def exhaustive():
    p=Buffered();counts1=Counter();out=[]
    for seed,k,h,sh in read(K/'design/opening.json'):
        f=p.start(seed);assert sha(raw(f))==sh
        b=f['board'];g=opening(f);seen=set();entries=[]
        for a in segments(g,[CODES[x['kind']]for x in b['hand']]):
            z=p(seed=seed,init=True,actions=a)
            assert z[0]==f
            loss,hist=replay(z,counts1)
            seq,=hist;seen.add(tuple(seq));entries.append([a,seq,loss,sha(raw(z))])
        assert seen=={x[0]for x in routes(g,counts(b['hand']))}
        counts1['physical']+=len(entries);counts1['equivalent']+=len(seen)
        out.append((seed,entries))
    p.close();put(OUT/'exhaust.gz',dict(c=counts1,rows=out));print(counts1,flush=True)
def online(s,lab,dp,depth):
    f=lab.start(s)
    seq=[];parts=[];t=depth;z=[f];b=BASE
    while 'board'in f:
        start=tick(dp.p)
        if not seq:ns=[opening(f)]
        g,h,b,x=deal(ns,f,b,0)
        l,u,_,act,c,stats=dp(int(t==depth),t,g,b,h)
        assert l==u and act
        # Determine public action types. Resolve each slot on the fresh visible menu.
        y=g;d=0;e=3
        for a in act:
            if a=='E':_,_,ns=finish(y,d)
            else:y,e,d,_=hit(y,e,d,a)
        taken=elapsed(start,dp.p)
        for a in act:
            tt=tick(dp.p);index=f['menu'].index(a);seq.append(index)
            slot=elapsed(tt,dp.p)
            for k in ('wall','cpu'):taken[k]+=slot[k]
            f,=lab(actions=[index]);z.append(f)
        parts.append(dict(t=t,word=act,l=l,c=c,stats=stats,**taken))
        t-=1
    cnt=Counter();loss,hist=replay(z,cnt);assert cnt['win']==1 and sum(o['c']for o in parts)==loss
    assert z==lab(seed=s,init=True,actions=seq)
    return dict(seed=s,tape=seq,parts=parts,loss=loss,counts=cnt,digest=sha(raw(z)),wall=sum(v['wall']for v in parts),cpu=sum(v['cpu']for v in parts))
def held():
    p=Buffered();q=Solver();obj=[]
    depth=[read(OUT/f'proof/{i}.gz')['t']for i in range(7)]
    for s,k,h,sh in read(K/'design/native.json'):
        rng=random.Random('native random '+str(s))
        f=p.start(s);assert sha(raw(f))==sh;z=[f];a=[]
        while 'board'in f:
            j=rng.randrange(len(f['menu']));a.append(j)
            f,=p(actions=[j]);z.append(f)
        c=Counter()
        try:loss,hist=replay(z,c)
        except Exception:
            put(OUT/f'incident/{s}.gz',z);print(s,a,flush=True);raise
        assert z==p(seed=s,init=True,actions=a)
        v=dict(seed=s,k=k,c=c,tape=a,hash=sha(raw(z)))
        if s%8<7:v['opt']=online(s,p,q,depth[s%8])
        obj.append(v)
    p.close();q.close()
    print('held',len(obj),sum(len(x['tape'])for x in obj),flush=True)
    put(OUT/'hold.gz',obj)
if __name__=='__main__':
    exhaustive();held()
