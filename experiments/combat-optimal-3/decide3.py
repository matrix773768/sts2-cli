from delta import *
from prove3 import OUT,file,engine,order
import gc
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
    def __init__(self,i,a,t):
        self.a=a;self.i=i;self.t=t;self.dp=DP(engine(a,t));self.start=1;self.q=cache(self.query)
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
        pool='opt'if valid else 'unknown'if 'unknown'in labels or (labels and selection is None) else 'miss'if labels else 'none'
        scores=z.get('scores')or []
        top=max((scores[j]for j in valid if j<len(scores)),default=None)
        score=scores[chosen]if chosen is not None and 0<=chosen<len(scores)else None
        return dict(off=off,start=start,act=actual,opt=p,paid=paid,optimal_paid=c,complete=complete,prefix=prefix,value=str(val),upper=str(up),Q=[str(l),str(u)],lo=str(max(F(0),l-up)),hi=str(u-val),resolved=(l==u and val==up),hit=tag(l,u,val,up),pool=pool,n=len(opts),best_indices=valid,actual_indices=matches,chosen=chosen,selection=selection,top=top,score=score,ties=[k for k,(_,ll,uu)in menu.items()if uu==val],unknown=sum(1 for k,(_,ll,uu)in menu.items()if ll==val<uu))
    def close(self):self.q.cache_clear();self.dp.close()
def rawfile(i,a,s):return K/f'pairs/{i}/{s}-{a}.gz'
def decision(i,a):return OUT/f'gap/{cell(i,a)}.gz'
def run(i,a,items,lab):
    t=read(file(i,a))['t']if file(i,a).exists()else 12
    t=14 if i==7 else min(max(t+1,10),16) if a not in (18,19,22)else min(max(t,10),15)
    q=Query(i,a,t);rows=[];seen=Counter();stats=Counter()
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
            turn=1
            for j,x in enumerate(v):
                x['turn']=turn
                turn+=x['act'][-1]=='E'
                x['copies']=sum(x['start'][1][4:])
                x['same']=max(x['start'][1][4:])
                x['next']=j+1 if j+1<len(v)else None
            assert c['death']or sum(x['paid']for x in v)==loss
            seen.update(x['hit']for x in v);stats.update(c)
            rows.append(dict(master=s,root=k,arm=arm,loss=loss,win=c['win'],c=c,log=v,digest=sha(raw(f)),t=q.t))
    q.close();put(decision(i,a),rows)
    print(cell(i,a),len(rows),dict(seen),stats['death'],now(),flush=True)
if __name__=='__main__':
    idx,n=map(int,sys.argv[1:3]);lab=Lab();items=read(K/'design.json')['pairs']
    todo=(order()+[(4,22)]) if len(sys.argv)==3 else [(7,a)for a in [0,1,2,4]]if sys.argv[3]=='B'else [(0,a)for a in [29,30,31]]
    for i,a in todo[idx::n]:
        if decision(i,a).exists():continue
        if not all(rawfile(i,a,s).is_file()for s,j,k,h in items if j==i):continue
        run(i,a,items,lab);gc.collect()
    lab.close()
