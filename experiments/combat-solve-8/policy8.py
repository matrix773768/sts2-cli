"""Complete repricing attempts for the actual rolling player, with explicit gaps."""
from inter8 import *
from readproof8 import ended
from localprice8 import Cut,compact
from fractions import Fraction
def evaluate(u,v,arm,cap,soft=2.4,override=None):
    g,root=subject(v)
    memo={};active=set();stats=Counter();at=NS();policy=[]
    def visit(s):
        if ended(s):return F(),0,0
        k=compact(s)
        if k in memo:return memo[k]
        if k in active:raise Cut('loop')
        if len(active)>=40:raise Cut('depth')
        if stats['calls']>=cap:raise Cut('work')
        if NS()-at>soft*1e9:raise Cut('seconds')
        active.add(k);stats['calls']+=1
        menu=u.menu(g,s)
        internal=bool(s[138]or s[243]or (s[79]==2 and not s[27]))
        if override is not None and len(active)==1:
            path=list(override)
        elif arm=='tail':
            word,n=map(int,u.call(g,'greedy',s,180,2))
            path=list(word.to_bytes(n,'little'))
            if internal:assert path==[0]==menu
        elif internal:
            assert menu==[0]
            path=[0];stats['forced']+=1
        else:
            q,_=quote(g,s,u,arm,0);path=q['path']
            stats['ns']+=q['ns']
        if len(active)==1:assert path==v['path']
        policy.append([str(s[0]),str(s[1]),str(s[2]),[[i,t]for i,t in enumerate(s[3:])if t],path])
        total=0
        for j,a in enumerate(path):
            assert a in (menu if j==0 else u.menu(g,s))
            if wire6.isdrink(s,a)or wire7.ppdrink(s,a):raise Cut('offer')
            cost,draw,turn,d,rows=u.step(g,s,a)
            total+=cost
            assert sum(w for w,_ in rows)==d and d>0
            if j+1<len(path):
                assert len(rows)==1 and not(turn or draw)
                s=rows[0][1]
        if len(rows)>1600:raise Cut('support')
        ev=F(total);hi=0;remaining=0
        stats['atoms']+=len(rows);stats['chance']+=int(len(rows)>1)
        for w,y in rows:
            assert w>0
            val,maximum,horizon=visit(y)
            ev+=w*val/d;hi=max(hi,maximum);remaining=max(remaining,horizon)
        active.remove(k);memo[k]=ev,total+hi,remaining+turn
        return memo[k]
    try:
        price,worst,horizon=visit(root)
        assert not active and len(memo)==len(policy)
        result=dict(status='complete',price=str(price),worst=worst,horizon=horizon,pi=policy)
    except Cut as ex:result=dict(status=str(ex))
    return dict(result,elapsed=(NS()-at)*1e-9,**stats)
def run(tag,arm,source,dest,cap='48',soft='2.4',subset='all'):
    preflight()
    q=read(Z/f'stops/{source}.gz')
    assert q['tag']==tag and q['policy']==arm
    if subset.startswith('@'):
        previous=read(Z/('proof/'+subset[1:]+'.gz'))
        assert previous['source']==source and previous['arm']==arm
        subset=','.join(str(r['i'])for r in previous['results']if r['status']in ('seconds','work'))
    counts=Counter();timer=time.perf_counter()
    with worker8(tag)as u:
        part=[]
        for i,v in enumerate(q['stops']):
            if subset!='all' and str(i)not in subset.split(','):continue
            r=dict(idx=i,source=source,tag=tag,arm=arm,id=v['id'],at=v['q'],limit=[int(cap),float(soft)])
            if v['constraint']=='finite':r.update(status='finite')
            else:r.update(evaluate(u,v,arm,int(cap),float(soft)))
            counts[r['status']]+=1;part.append(r)
            if len(part)>=64:
                save(f'policy/{dest}/{part[0]["idx"]}.gz',part);part=[]
                print(i,counts,round(time.perf_counter()-timer,1),timestamp(),flush=True)
        if part:save(f'policy/{dest}/{part[0]["idx"]}.gz',part)
        print(counts,round(time.perf_counter()-timer,1),timestamp(),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
