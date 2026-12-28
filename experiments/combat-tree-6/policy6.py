"""Price the actual frozen controller at each observed divergence, isolating segment regret from suffix play."""
from verify6 import *
def priceonline(p,alt,r,name,at,entry,original,step,known,cap):
    arm,variant=name.split('-')
    # The state is public and complete. Mode 4 gating does not read absolute turn.
    plan=PROGRAM[variant] if not original else PROGRAM['B']
    oracle=Reader(alt,r);root=tuple(entry)
    budget=plan[2]-step[1]+1 if not original else 0
    assert budget>=0 and (plan[0]==0 or plan[6]==4)
    graph={};records=[];index={};open_set=set();stop=Counter()
    def idx(x):
        if x not in index:index[x]=len(index)
        return index[x]
    def rec(s,n,h):
        if won(s):return F(),0
        k=(s,n)
        if k in open_set:raise ValueError('cycle')
        if k in graph:
            value,depth=graph[k]
            if depth+h>128:raise ValueError('horizon')
            return value,depth
        if h>=128 or len(graph)+len(open_set)>=cap:raise OverflowError('decision coverage')
        open_set.add(k)
        x=plan[:];x[2]=n
        # Tree choice has no access to the rollout ticket. Use an unused fixed value.
        v=game(p,r,42,x,arm,0,s);t=v['T'][0];route=path(t)
        if k==(root,budget):assert route==known
        remaining=n-len(v.get('J',[]));assert remaining>=0
        if t[4]==1:
            z,w,keys,proof=attest(p,alt,r,s,x,arm,v['J'][0])
            result=F(z['policy']);depth=1+max((a[0]for a in proof),default=0)
            assert depth+h<=128
            records.append(dict(i=idx(k),proof=z,value=str(result),route=route))
        else:
            assert t[4]in (0,3)
            fee,d,law=oracle.segment(s,route)
            assert fee==t[3]and d>0 and len(law)
            result=F(fee);depth=1;l=[]
            if len(law)>2500:raise OverflowError('fanout')
            for y,w in law.items():
                val,a=rec(y,remaining,h+1);depth=max(depth,a+1)
                result+=F(w,d)*val
                l.append([idx((y,remaining)),w])
            records.append(dict(i=idx(k),cost=fee,route=route,den=d,links=l,value=str(result),src=t[4]))
        open_set.remove(k)
        graph[k]=result,depth
        return graph[k]
    rootid=idx((root,budget))
    try:
        v,depth=rec(root,budget,at)
        assert depth+at<=128
    except OverflowError as ex:
        v=None;stop[str(ex)]+=1
    return dict(memo=records,table=list(index),stop=stop,root=rootid,value=''if v==None else str(v))
def changed():
    lock();rows=get('pool.gz')
    (OUT/'policy').mkdir(exist_ok=True)
    todo=sorted(tab('REPRICE.csv'),key=lambda x:(x['source']!='proof',int(x['pos']),x['arm']))
    def local(worker):
        with serve(TAG)as p,ref()as alt:
            for brief in todo[worker::4]:
                pos=int(brief['pos']);name=brief['arm'];at=int(brief['step'])
                base=f'{pos}-{name}-{at}.gz';file='policy/'+base
                if (OUT/file).exists():continue
                r=rows[pos//4];u=get('price/'+base);q=get(f'math/{pos}.gz')
                v=q['games'][name]
                assert not any(t[4]for t in v['T'][:at])
                j=next(z for z in v['J']if z[0]==at)
                vals=[]
                for i in (0,1):
                    result=priceonline(p,alt,r,name,at,u['x'],i==0,j,u['z'][i]['route'],700 if brief['source']=='proof'else 420)
                    if result['value']:assert F(result['value'])>=F(u['z'][i]['l'])
                    vals.append(result)
                a,b=[t['value']for t in vals]
                gain=str(F(a)-F(b))if a and b else ''
                if j[4]==1:
                    assert F(b)<=F(j[8],Q)and (not a or F(a)>=F(j[5],Q))
                z=dict(pos=pos,arm=name,step=at,source=brief['source'],base=a,controller=b,saved=gain,
                  proved=brief['min_gain'],observed=brief['saved'],n0=len(vals[0]['memo']),n1=len(vals[1]['memo']))
                print(pos,name,a,b,gain);save(file,dict(summary=z,v=vals))
    with ThreadPoolExecutor(4)as thread:list(thread.map(local,range(4)))
    table('POLICY.csv',[get('policy/{}-{}-{}.gz'.format(x['pos'],x['arm'],x['step']))['summary']for x in todo])
def missed():
    lock();r,_,_=diagnostic(392)
    pt=get('checks/deep.gz')[-1];out=[]
    with ref()as alt,serve(TAG)as p,old.serve('v1',MODELS)as base:
        rd=Reader(alt,r)
        for t,u in enumerate(pt['path']):
            x=tuple(u['s']);z=u['v']
            q=old.roots(old.play(base,r,0,flags=9,state=x))[0]
            assert [q['path'],q['l']]==z['T'][0][1:3]
            level=prior.band(p,r,x,3,1)
            facts=rd.inspect(x,level);assert F(facts['value'])==0
            prices=[]
            for a in q['a']:
                route=list(a[19].to_bytes(a[20],'little'))
                fee,d,law=rd.segment(x,route);lo=F(fee);hi=lo
                for y,w in law.items():
                    if won(y):continue
                    b=prior.band(p,r,y,4)['O'][0]
                    lo+=F(w*b[1],d*Q)
                    if b[2]==INF:hi=None
                    if hi!=None:hi+=F(w*b[2],d*Q)
                prices.append(dict(id=a[0],route=route,l=str(lo),u=''if hi==None else str(hi)))
            lower=min(F(v['l'])for v in prices);best=min(F(v['u'])for v in prices if v['u'])
            print(t,q['n'],[v['route']for v in prices if F(v['l'])==lower][:6],lower,best,facts)
            out.append(dict(menu=prices,full=level,verified=facts))
        assert len(out)==3 and pt['weight']==2
    save('checks/third.gz',out)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
