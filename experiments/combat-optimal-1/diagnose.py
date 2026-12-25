from replay1 import *
from bridge import code
from collections import defaultdict
def decode(g,slots,indices):
    e=3;d=0;seq=[]
    for v in indices:
        a,j=indexed(g,slots,e)[v]
        seq.append(a)
        if a=='E':break
        g,e,d,_=hit(g,e,d,a);slots=slots[:j]+slots[j+1:]
        if not any(g[1]):break
    return tuple(seq)
def lower(a):
    return min(x[0] for x in a),min(x[1] for x in a)
def desc(v):
    if v==math.inf:return 'inf'
    return str(v)
def tag(a,v):
    return 'optimal'if a[1]==v else 'miss'if a[0]>v else 'unknown'
class Q:
    def __init__(self):
        self.dp=Solver();self.start=1;self.q=cache(self.query)
    def query(self,t,g,b,h):
        v,y,m,p,c,_=self.dp(self.start,t,g,b,h);self.start=0
        assert v==y,(v,y,g,h,b)
        v=F(v);d={}
        for seq,pay,x,n in routes(g,h):
            a,k,*_=self.dp(0,t,g,b,h,seq)
            d[seq]=(F(a),F(k)if k!='inf'else math.inf,pay,n)
        assert min(a[0]for a in d.values())==min(a[1]for a in d.values())==v
        return v,p,d
    def assess(self,w,row):
        i=row['seed']%8;seqs=row['history'];b=BASE;off=0;log=[];total=0;upto=0
        by={x['step']:x for x in w['search_log']}
        states=[w['audit_root_public']['board']]
        # reconstructed in a fresh process, including the actually revealed intent
        frames=self.lab(seed=row['seed'],init=True,actions=w['tape'])
        assert states[0]==frames[0]['board']and replay(frames,Counter())==(row['loss'],seqs)
        if i==7:return log,0,0
        ns=[opening(frames[0])]
        for j,seq in enumerate(seqs):
            f=frames[off];g,h,b,_=deal(ns,f,b,0)
            v,p,d=self.q(12-j%2,g,b,h)
            a=tuple(seq);l,u,c,ns=d[a]
            z=by.get(off,{});pool=[];slots=[CODES[x['kind']]for x in f['board']['hand']]
            assert decode(g,slots,w['tape'][off:off+len(a)])==a
            for idx,y in enumerate(z.get('options',[])):
                part=decode(g,slots,y['actions'])
                assert len(part)==len(y['actions'])
                val=lower([r for act,r in d.items()if act[:len(part)]==part])
                scores=z.get('scores')or []
                score=scores[idx]if idx<len(scores)else None
                pool.append([tag(val,v),part,score])
            pooltag='none'if not pool else 'optimal'if any(r[0]=='optimal'for r in pool)else 'unknown'if any(r[0]=='unknown'for r in pool)else 'miss'
            chosen=z.get('chosen')
            active=pool[chosen]if chosen is not None and chosen<len(pool)else None
            at=tag((l,u),v)
            op=[q[2]for q in pool if q[0]=='optimal'and q[2]is not None]
            res=dict(g=g,h=h,b=b,future=str(v-d[p][2]),value=str(v),p=p,cost=d[p][2],actual=a,paid=c,lo=str(l-v),hi=desc(u-v),tag=at,pool=pooltag,n=len(pool),
              chosen=chosen,selected=active,scoreOptMax=max(op)if op else None,commit=(a[:len(active[1])]==active[1])if active else None,
              ties=[k for k,r in d.items()if r[1]==v],unknown=sum(r[0]==v and r[1]>v for r in d.values()),por=z.get('por_decision'),offset=off)
            log.append(res);off+=len(a);total+=l-v;upto+=u-v
        assert off==len(w['tape'])and not ns
        return log,str(total),desc(upto)
def run(folder,rows):
    q=Q();q.lab=Buffered();events=[];by=Counter()
    for j,row in enumerate(rows):
        f=folder/'raw'/('{}-{}.gz'.format(row['seed'],row['arm']))
        assert hashfile(f)==row['digest']
        w=read(f)['w']
        try:log,lo,hi=q.assess(w,row)
        except Exception:
            print('error',row['seed'],row['arm'],flush=True);raise
        by.update(v['tag']for v in log)
        events.append(dict(seed=row['seed'],arm=row['arm'],log=log,l=lo,u=hi))
        if j%300==0:print(now(),j,by,q.q.cache_info(),flush=True)
    q.lab.close();q.dp.close()
    print(by,flush=True);put(folder/'diagnosis.gz',events)
if __name__=='__main__':
    folder=K/('pilot/h5'if len(sys.argv)>1 else 'results/pairs')
    run(folder,read(folder/'run.gz'))
