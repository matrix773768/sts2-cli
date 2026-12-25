from fight4 import *
def decoded(a,g,e,d,slots,path):
    seq=[]
    for n in path:
        m=encode(a,g,slots,e)
        if n>=len(m):return ()
        k,j=m[n];seq.append(k)
        if k=='E'or k[0]in 'PR':break
        h=tuple(slots.count(l)for l in range(10))
        g,_,e,d,_=step(a,g,h,e,d,k);slots=slots[:j]+slots[j+1:]
        if dead(g):break
    return tuple(seq)
def hi(y):return math.inf if y=='inf'else F(y)
def tag(l,u,v,w):return 'opt'if v==u else 'miss'if w<l else 'unknown'
class Query:
    def __init__(self,i,a,t,solver,reset):
        self.a=a;self.i=i;self.t=t;self.dp=solver;self.start=reset;self.q=cache(self.query)
    def query(self,g,h,b,e,d):
        l,u,m,p,c,stats,menu,_=self.dp.call(self.start,self.a,self.t,g,b,h,e,d,True)
        self.start=0
        v=F(l)
        return v,hi(u),p,c,{k:(z,F(q),hi(r))for k,(z,q,r)in menu.items()}
    def row(self,w,frames,off,start,actual,paid,log):
        g,h,b,e,d=start
        val,up,p,c,menu=self.q(*start)
        _,l,u=menu[actual];assert menu[actual][0]==paid and l>=val
        z=log.get(off,{});slots=[kind(k)for k in frames[off]['board']['hand']]
        assert set(menu)==set(segments(self.a,g,h,e,d))
        assert actual==decoded(self.a,g,e,d,slots,w['tape'][off:off+len(actual)])
        opts=z.get('options',[]);chosen=z.get('chosen')
        labels=[];matches=[];valid=[];selection=None;complete=[];prefix=[]
        for j,path in enumerate(opts):
            k=decoded(self.a,g,e,d,slots,path)
            if not k:labels.append('unknown');continue
            if k in menu:_,ll,uu=menu[k]
            else:
                options=[v for a,v in menu.items()if a[:len(k)]==k]
                if not options:labels.append('unknown');continue
                ll=min(x[1]for x in options);uu=min(x[2]for x in options)
            lab=tag(ll,uu,val,up);labels.append(lab)
            if lab=='opt':
                valid.append(j);(complete if k in menu else prefix).append(j)
            if j==chosen:selection=(k,lab,actual[:len(k)]==k)
            if k==actual:matches.append(j)
        pool='opt'if valid else 'unknown'if 'unknown'in labels or (labels and (selection is None or not matches)) else 'miss'if labels else 'none'
        scores=z.get('scores')or []
        top=max((scores[j]for j in valid if j<len(scores)),default=None)
        score=scores[chosen]if chosen is not None and 0<=chosen<len(scores)else None
        return dict(depth=self.t,off=off,start=start,act=actual,opt=p,paid=paid,optimal_paid=c,complete=complete,prefix=prefix,value=str(val),upper=str(up),Q=[str(l),str(u)],lo=str(max(F(0),l-up)),hi=str(u-val),resolved=(l==u and val==up),hit=tag(l,u,val,up),pool=pool,n=len(opts),best_indices=valid,actual_indices=matches,chosen=chosen,selection=selection,top=top,score=score,ties=[k for k,(_,ll,uu)in menu.items()if uu==val],unknown=sum(1 for k,(_,ll,uu)in menu.items()if ll==val<uu))
    def close(self):self.q.cache_clear()
def execute(lab,i,a,s,solve,t):
    f=lab.start(s);ns=[origin(i,a,f)];frames=[f];tape=[];parts=[];bag=deck(a)
    e=3;d=0;new=True
    while 'board'in f:
        if new:g,h,bag=see(a,f,ns,bag)
        seq,c,l=solve(t,g,bag,h,e,d)
        paid,targets,n,j=boundary(a,g,h,bag,e,d,seq);assert paid==c and len(seq)==j
        for k in seq:
            m=f['menu'].index(k);tape.append(m);f,=lab(actions=[m]);frames.append(f)
        parts.append([seq,c,l])
        if not targets or 'board'not in f:break
        new=bool(targets[0][0]);e=targets[0][4];d=targets[0][5]
        if new:t=max(0,t-1);ns=[y[1]for y in targets]
        else:
            v=f['board'];h=counts(v['hand']);bag=counts(v['bag'],True)
            [g]=[x[1]for x in targets if (x[2],x[3])==(bag,h)]
    return frames,tape,parts
