"""Read offline menus independently. Do not let exact values enter the proposals."""
from swap import *
from link_menu import ARCS,BASE,cases
def read_tables(a):
    states,idx=cases(a)
    seen={}
    for m in ARCS:
        p=BASE/f'{m}-{a}.gz';ack=read(p.with_suffix('.ok'))
        assert ack['Q']==digest(result(a))and ack['sha']==digest(p)and ack['n']==len(idx)
        with gzip.open(p)as f:groups=orjson.loads(f.read())
        z={key:q for key,seed,q in groups}
        assert set(z)==set(idx)and all(seed==(1<<40)+(a<<32)+(j<<10)for j,seed,x in groups)
        seen[m]=z
    return states,idx,seen
def choose(k,raw):
    n=len(raw)
    pred=np.array([r[2]for r in raw])
    real=np.array([r[3]for r in raw])
    sim=np.array([r[4]for r in raw])
    assert sim.shape==(n,66)
    def pick(v):
        if min(v)>=v[k]-1.e-8:return k
        return int(np.argmax(v<min(v)+1.e-8))
    delta=sim[k]-sim
    def grades(z):
        return z.mean(axis=1),.45+.48*z.std(axis=1,ddof=1)/z.shape[1]**.5
    forecast=np.mean(sim,axis=1)
    pilot,cut=grades(delta[:,:18]);test,fee=grades(delta[:,18:])
    score=pilot-.9*cut;best=np.argmax(score)
    p=int(best)if score[best]>0 else k
    h=p if p!=k and test[p]+.1*score[p]>fee[p]else k
    return dict(quote=pick(pred),roll=pick(real),sample=pick(-pilot),screen=p,confirm=h,wide=pick(forecast)),pred,real,forecast,pilot,test
def results(a):
    states,idx,seen=read_tables(a)
    events=[];obs=[]
    input_t={(r['s'],r['idx']):r for r in inputs(a)['rows']if r['m']=='T'}
    examples={}
    for j,(w,opts,proposal,members)in idx.items():
        turn,st,h,V,opt,menu=states[j]
        assert len(opts)==len(set(opts))
        k=opts.index(w)
        true=np.array([float(menu[u][1]-V)for u in opts])
        key='R'if a in CELLS[::2]else 'P'
        t=true[k]
        assert min(true)>-1e-8
        def add(m,way,word,ideal=0,under=0,quoted=0,correct=0,init=0,recheck=0,candidates=0):
            actual=float(menu[word][1]-V);change=t-actual
            numbers=dict(R=actual,miss=min(true),T=t,changed=int(w!=word),decision=int(abs(change)>E),
                fix=max(change,0),harm=max(-change,0),net=change,early=change*(turn<2),end=change*(turn>=5),middle=change*(2<=turn<5),
                ideal=ideal,real=under,quote=quoted,accurate=correct,initial=init,independent=recheck,source=candidates)
            assert abs(actual-t+change)<E
            if way!='free':assert actual>=min(true)-E
            for s,z in members:
                events.append((s,m,way,numbers))
            for sign,name in [(1,'correct'),(-1,'wrong')]:
                q=(m,way,name)
                if sign*change>examples.get(q,{}).get('size',E):
                    examples[q]=dict(a=a,key=j,turn=turn+1,player=m,way=way,kind=name,master=members[0][0],
                       hand=op.hand(st[1]),bag=op.hand(st[2]),g=str(st[0]),before=op.show(op.word(w)),after=op.show(op.word(word)),
                       size=sign*change,**numbers)
        for s,z in members:
            r=input_t.pop((s,z))
            assert r['key']==j and abs(r['metrics']['regret']-t)<E and abs(r['metrics']['miss']-min(true))<E
        add('T','menu',opts[np.argmin(true)])
        add('D21','free',proposal)
        for m in ARCS:
            top,low,q,_=seen[m][j]
            if m=='D21':assert top==proposal
            assert opts==[u[0]for u in q]and all(fee==menu[u][0]for u,fee,*_ in q)
            picks,quote,real,forecast,pilot,test=choose(k,q)
            assert np.min(real-true-float(V))>=-E
            for way,v in picks.items():
                add(m,way,opts[v],true[k]-true[v],real[k]-real[v],quote[k]-quote[v],forecast[k]-forecast[v],
                    pilot[v],test[v],int(v!=k))
            for way,x in [('quote',quote),('roll',real),('samples',forecast)]:
                e=x-x[k]-true+t
                obs.append(dict(a=a,side=key,j=j,arm=m,way=way,visits=len(members),turn=turn+1,
                    count=len(opts)-1,absolute=abs(e).sum(),bias=e.sum(),squared=(e@e),
                    sign=sum((true-t)*(x-x[k])< -E)))
    assert not input_t
    agg=defaultdict(Counter)
    for s,m,t,r in events:agg[s,m,t].update(r)
    records=[dict(a=a,side=key,master=s,arm=m,way=t,**v)for(s,m,t),v in agg.items()]
    assert len(records)==360*(len(ARCS)*6+2)
    return records,obs,list(examples.values())
def main():
    allrows=[];obs=[];examples=[]
    for a in CELLS:
        r,o,e=results(a)
        allrows+=r;obs+=o;examples+=e
        print(a,len(r),len(o),flush=True)
    for name,d in [('entries',allrows),('errors',obs)]:
        with gzip.open(BASE/(name+'-numeric.jsonl.gz'),'xb',compresslevel=3)as f:
            for row in d:f.write(orjson.dumps(row,option=orjson.OPT_SERIALIZE_NUMPY)+b'\n')
    save(DOC/'LINK-EXAMPLES.csv',examples)
    rng=np.random.default_rng(757649)
    mat=np.vstack([np.ones(360)/360,rng.multinomial(360,np.ones(360)/360,B)/360])
    seeds=sorted(validate()['seeds']);stats=[];paired=[];err=[]
    names=[(x['arm'],x['way'])for x in allrows if x['a']==CELLS[0]and x['master']==seeds[0]]
    fields=list(allrows[0])[5:]
    raw={(x['a'],x['master'],x['arm'],x['way']):[x[k]for k in fields]for x in allrows}
    for name,cells in [('all',CELLS),('R',CELLS[::2]),('P',CELLS[1::2])]+[(str(a),[a])for a in CELLS]:
        vals={}
        for m,t in names:
            x=np.array([[raw[a,s,m,t]for s in seeds]for a in cells]).mean(axis=0)
            f=dict(group=name,arm=m,way=t,**dict(zip(fields,x.mean(axis=0))))
            for k in ('R','net','fix','harm'):
                v=mat@x[:,fields.index(k)]
                ci(f,k,v)
                if k=='R':vals[m,t]=v
            stats.append(f)
        for m in ARCS:
            for t in ('quote','roll','samples'):
                v=[u for u in obs if u['a']in cells and u['arm']==m and u['way']==t]
                def z(k):return sum(u['visits']*u[k]for u in v)
                n=z('count')
                err.append(dict(group=name,arm=m,way=t,alternatives=n,mae=z('absolute')/n,bias=z('bias')/n,
                    rmse=(z('squared')/n)**.5,opposite=z('sign')/n))
        def compare(i,j):
            q=dict(group=name,old='-'.join(i),new='-'.join(j))
            ci(q,'improvement',vals[i]-vals[j]);paired.append(q)
        for m in ARCS:
            for t,u in [('quote','roll'),('roll','sample'),('sample','screen'),('screen','confirm'),('sample','wide'),('quote','confirm')]:
                compare((m,t),(m,u))
            if m!='D21':
                for t in ('quote','roll','sample','confirm','wide'):compare((m,t),('D21',t))
        compare(('D21','quote'),('D21','free'))
    for suffix,tab in [('COST',stats),('CHANGE',paired),('ERROR',err)]:save(DOC/('LINK-'+suffix+'.csv'),tab)
    print([(u['arm'],u['way'],round(u['R'],4))for u in stats if u['group']=='all'])
if __name__=='__main__':
    if len(sys.argv)>1:print(len(results(int(sys.argv[1]))[0]))
    else:main()
