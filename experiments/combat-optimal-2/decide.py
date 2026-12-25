from delta import *
from prove2 import OUT,file,engine
import gc
def decoded(a,g,e,d,slots,path):
    seq=[]
    for n in path:
        m=encode(a,g,slots,e)
        if n>=len(m):return ()
        k,j=m[n];seq.append(k)
        if k=='E'or k.startswith('A')and a in (9,10):break
        h=tuple(slots.count(l)for l in range(5))
        g,_,e,d,_=step(a,g,h,e,d,k);slots=slots[:j]+slots[j+1:]
        if dead(g):break
    return tuple(seq)
def hi(y):return math.inf if y=='inf'else F(y)
def tag(l,u,v):return 'opt'if v==u else 'miss'if v<l else 'unknown'
class Query:
    def __init__(self,i,a,t):
        self.a=a;self.i=i;self.t=t;self.dp=DP(engine(a,t));self.start=1;self.q=cache(self.query)
    def query(self,g,h,b,e,d):
        l,u,m,p,c,stats,menu,_=self.dp.call(self.start,self.a,self.t,g,b,h,e,d,True)
        self.start=0
        assert l==u,(self.i,self.a,g,l,u)
        v=F(l)
        return v,p,c,{k:(z,F(q),hi(r))for k,(z,q,r)in menu.items()}
    def row(self,w,frames,off,start,actual,paid,log):
        g,h,b,e,d=start
        val,p,c,menu=self.q(*start)
        _,l,u=menu[actual];assert menu[actual][0]==paid and l>=val
        z=log.get(off,{});slots=[kind(k)for k in frames[off]['board']['hand']]
        assert actual==decoded(self.a,g,e,d,slots,w['tape'][off:off+len(actual)])
        opts=z.get('options',[]);chosen=z.get('chosen')
        labels=[];matches=[];valid=[];selection=None
        for j,path in enumerate(opts):
            k=decoded(self.a,g,e,d,slots,path)
            if not k:labels.append('unknown');continue
            if k in menu:_,ll,uu=menu[k]
            else:
                options=[v for a,v in menu.items()if a[:len(k)]==k]
                if not options:labels.append('unknown');continue
                ll=min(x[1]for x in options);uu=min(x[2]for x in options)
            lab=tag(ll,uu,val);labels.append(lab)
            if lab=='opt':valid.append(j)
            if j==chosen:selection=(k,lab,actual[:len(k)]==k)
            if k==actual:matches.append(j)
        pool='opt'if valid else 'unknown'if 'unknown'in labels else 'miss'if labels else 'none'
        scores=z.get('scores')or []
        top=max((scores[j]for j in valid if j<len(scores)),default=None)
        score=scores[chosen]if chosen is not None and 0<=chosen<len(scores)else None
        return dict(off=off,start=start,act=actual,opt=p,paid=paid,optimal_paid=c,value=str(val),lo=str(l-val),hi=str(u-val),hit=tag(l,u,val),pool=pool,n=len(opts),best_indices=valid,actual_indices=matches,chosen=chosen,selection=selection,top=top,score=score,ties=[k for k,(_,ll,uu)in menu.items()if uu==val],unknown=sum(1 for k,(_,ll,uu)in menu.items()if ll==val<uu))
    def close(self):self.q.cache_clear();self.dp.close()
def rawfile(i,a,s):return K/f'pairs/{i}/{s}-{a}.gz'
def decision(i,a):return OUT/f'gap/{cell(i,a)}.gz'
def run(i,a,items,lab):
    t=read(file(i,a))['t']
    q=Query(i,a,max(t+2,12));rows=[];seen=Counter();stats=Counter()
    for s,ix,k,h in items:
        if i!=ix:continue
        data=read(rawfile(i,a,s));assert data['master']==s and data['k']==k
        if a==0:assert h==data['init']
        n=seed(s,i,a)
        for arm in ['P','W']:
            w=data[arm];assert w['world']==n
            assert w['por']['cap']==(192 if arm=='P'else 2816)
            f=lab(seed=n,init=True,actions=w['tape'])
            assert sha(raw(f[0]))==data['init'] and len(f)==len(w['tape'])+1
            c=Counter();g,loss,hist=replay(n,f,c)
            assert rid(g)==k and w['end']==[[bool(c['win']),f[-1]['settled']]]
            assert (w['status']=='BattleVictory')==bool(c['win'])
            assert c['win']+c['death']==1
            by={x['step']:x for x in w['log']}
            try:v=[q.row(w,f,off,start,act,pay,by)for off,start,act,pay in hist]
            except Exception:
                print('error',n,i,a,arm,flush=True);raise
            assert c['death']or sum(x['paid']for x in v)==loss
            seen.update(x['hit']for x in v);stats.update(c)
            rows.append(dict(master=s,root=k,arm=arm,loss=loss,win=c['win'],c=c,log=v,digest=sha(raw(f)),t=q.t))
    q.close();put(decision(i,a),rows)
    print(cell(i,a),len(rows),dict(seen),stats['death'],now(),flush=True)
if __name__=='__main__':
    idx,n=map(int,sys.argv[1:]);lab=Lab();items=read(K/'design.json')['pairs']
    for j,(i,a)in enumerate(cases()):
        if j%n==idx and not decision(i,a).exists():run(i,a,items,lab);gc.collect()
    lab.close()
