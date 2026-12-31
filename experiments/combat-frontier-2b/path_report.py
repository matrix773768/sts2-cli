"""Reprice schedules by forward probability mass; check each Bellman equality exactly."""
from payments import *
def pack(s):
    g,h,b,e,d=s
    return tuple(g),tuple(h),tuple(b),e,d
def walk(a,label):
    z=HOME/f'{a}-{label}.gz'
    ack=read(z.with_suffix('.ok'));assert ack['sha']==digest(z)
    with gzip.open(z)as f:record=orjson.loads(f.read())
    ref={pack(s):(F(q),w,c)for s,q,w,c in record['evidence']}
    assert len(ref)==ack['calls']
    start=pack(record['s']);turn=start[0][5];seen=set();summary=[];allturn=[];first=[]
    for m,v in zip(['T','D21'],record['paths'],strict=True):
        work={start:(F(1),F(1))}
        turns=defaultdict(lambda:[F()for _ in range(5)])
        zero=F()
        after=F()
        while work:
            nxt=defaultdict(lambda:[F(),F()])
            for s,(p,clean)in work.items():
                g,h,b,e,d=s
                if s==start:
                    c=F(v['price']);w=v['word'];pay=v['fee']
                else:
                    c,w,pay=ref[s]
                    seen.add(s)
                cost,ch=edges(a,s,w)
                assert pay==cost and sum(k*ref[t][0]for k,t in ch)+cost==c
                if s==start:
                    after=sum(F(q)*F(untouched)for q,t,value,untouched,word in v['first'])
                    assert after==F(v['zero_after_word'])
                q=turns[g[5]]
                q[0]+=p*cost
                if not ch:
                    zero+=clean
                    q[3]+=p;q[4]+=p
                if w[-1]=='E':
                    alive=ch[0][1][0]
                    assert alive[5]==g[5]+1
                    for k in (1,2):q[k]+=p*(alive[k]>0)
                    q[3]+=p
                assert cost==0 or w[-1]=='E'
                for u,t in ch:
                    nxt[t][0]+=p*u
                    if not cost:nxt[t][1]+=clean*u
            work=nxt
        assert (not v['fee'] and after==zero)or (v['fee'] and not zero)
        assert len(turns)==len(v['turns'])
        for k,u in enumerate(v['turns']):
            h=turn+k
            assert list(map(F,u))==turns[h]
            x,y=op.attack((19,1,1,0,0,h,0,0,0,0,0),0),op.attack((19,1,1,0,0,h,0,0,0,0,0),1)
            q,left,right,active,dead=map(float,turns[h])
            allturn.append(dict(a=a,label=label,arm=m,turn=h+1,relative=k,active=active,
                zero_alive=left,one_alive=right,finish=dead,due_0=left*math.prod(x),due_1=right*math.prod(y),payment=q))
        raw=record['source']
        plan=op.show(v['word'])
        end=list(turns)
        info=dict(a=a,label=label,master=raw['master'],turn=turn+1,arm=m,word=plan,
            price=float(F(v['price'])),to_boundary=v['fee'],now=float(F(v['current'])),future=float(F(v['future'])),
            zero_after_commit=float(after),if_failed=float(F(v['conditional']))if v['conditional']else '',
            pay_next=float(turns[turn+1][0]),pay_2=float(turns[turn+2][0]),finish_next=float(sum(turns[k][4]for k in (turn,turn+1))),
            finish_2=float(sum(turns[k][4]for k in (turn,turn+1,turn+2))),mean=sum(float(turns[k][3])for k in end),max=len(end))
        summary.append(info)
        u={}
        for mass,s,price,clean,action in v['first']:
            g,h,b,e,d=pack(s)
            key=(g[5],op.hand(h),op.hand(b))
            assert key not in u and F(price)==ref[pack(s)][0]and action==ref[pack(s)][1]
            u[key]=dict(p=F(mass),q=F(price),word=op.show(action),clean=F(clean))
        first.append(u)
    assert seen==set(ref)
    x,y=first;rows0=[]
    if set(x)==set(y) and all(x[k]['p']==y[k]['p']for k in x):
        difference=F()
        for k,r in x.items():
            gain=r['q']+summary[0]['to_boundary']-y[k]['q']-summary[1]['to_boundary']
            rows0.append(dict(a=a,label=label,turn=k[0]+1,hand=k[1],bag=k[2],mass=str(r['p']),
                T=r['word'],D21=y[k]['word'],old=float(r['q']),new=float(y[k]['q']),old_zero=float(r['clean']),
                new_zero=float(y[k]['clean']),gain=float(gain),conditional_gain=str(gain)))
            difference+=r['p']*gain
        assert difference==F(record['margin'])
    return summary,allturn,rows0
def main():
    s=[];t=[];h=[]
    for a in TARGET:
        for label in ('correct','damage'):
            safe(False)
            p,q,v=walk(a,label);s+=p;t+=q;h+=v
            print(a,label,len(v),*[round(u[f],4)for u in p for f in ('price','zero_after_commit')],flush=True)
    for name,val in [('CASES',s),('TIMELINE',t),('HANDS',h)]:save(DOC/('PAY-'+name+'.csv'),val)
if __name__=='__main__':main()
