"""All witnesses: independent physical distribution, full legal lower and policy verifier."""
from match6 import *
sys.path.insert(1,str(T5))
from witness5 import Reader,ref,words,won
from functools import lru_cache
from cold5 import code
def check(rd,s,v,identity):
    assert identity==[sha(raw(rd.r['code'])),digest(LIB),'paid-HP-v1']
    j=v['J'][0]
    assert j[4]==1 and j[2]!=j[3] and j[3]==j[7] and j[8]<j[5]
    count=Counter();data={};graph={}
    for b,t,a,l,u,w,*xs in v['V']:
        key=(b,t,tuple(xs));row=(a,l,u,w)
        assert data.setdefault(key,row)==row
    assert len(data)==j[12]
    @lru_cache(None)
    def lower(key):
        b,t,x=key
        if won(x) or key not in data:return 0
        l=data[key][1]
        count['lower']+=1
        if not l:return 0
        menu=rd.menu(x);assert menu
        for a in menu:
            fee,dturn=words(rd.p,rd.r,x,'charge',a)
            count['legal']+=1
            if fee*Q>=l:continue
            cost,draw,turn,d,law=rd.step(x,a)
            assert fee==cost and dturn==turn
            assert fee*Q*d+sum(w*lower((b-1,t-turn,y)) for y,w in law.items())>=l*d
            count['lower_children']+=len(law)
        return l
    @lru_cache(None)
    def trace(key):
        b,t,x=key
        if won(x):return F(),0
        assert key in data and b>=1 and t>=0
        a,l,u,w=data[key]
        assert u<INF and a in rd.menu(x)
        c,draw,turn,d,law=rd.step(x,a)
        total=F(c);worst=c
        for y,z in law.items():
            value,top=trace((b-1,t-turn,y));total+=F(z,d)*value
            worst=max(worst,c+top)
        assert w==worst and l<=Q*total<=u
        count['upper']+=1;count['policy_children']+=len(law)
        count['forks']+=len(law)>1
        graph[key]=(a,c,turn,law)
        return total,w
    def edge(idx,upper):
        z,=[u for u in v['A6']if u[1]==idx]
        route=list(z[2].to_bytes(z[3],'little'));x=tuple(s)
        for i,a in enumerate(route):
            assert a in rd.menu(x)
            if i+1<len(route):x=next(iter(rd.step(x,a)[4]))
        c,d,law=rd.segment(tuple(s),route)
        assert z[4]==c and z[9] and len(law)==z[10]
        den=z[9];rows={tuple(g[9:]):g for g in v['G']if g[1]==idx}
        assert set(law)==set(rows) and sum(g[2]for g in rows.values())==den
        total=F(c);cap=c;computed=0;keys={};missing=0
        for x,w in law.items():
            _,_,weight,lo,hi,b,t,worst,h=rows[x][:9]
            assert w*den==weight*d and 0<=lo<=hi
            if hi==INF:missing+=weight
            if upper:
                val,top=trace((b,t,x));assert val*Q<=hi<INF and worst==top
                computed+=weight*hi;cap=max(cap,c+top)
                total+=F(w,d)*val;keys[x]=(b,t,x)
            else:
                # A state may have tightened in a shallower pass or in a sibling lookup.
                if lo:
                    assert any(data.get((12+2*k,k,x),(0,0))[1]>=lo and lower((12+2*k,k,x))>=lo for k in range(h))
                computed+=weight*lo;total+=F(w,d)*F(lo,Q)
        count['root_rows']+=len(law)
        assert z[11]==missing
        if upper:
            assert not missing and z[8]==j[8]==c*Q+(computed+den-1)//den and cap<=z[13]==j[9]
            assert path(v['T'][0])==route
        else:assert z[7]==j[5]==c*Q+computed//den
        return total,cap,keys,F(missing,den)
    left,_,_,missing=edge(j[2],False);right,top,roots,empty=edge(j[3],True)
    assert empty==0
    assert right<=F(j[8],Q)<F(j[5],Q)<=left
    lower.cache_clear();trace.cache_clear()
    return dict(L=str(F(j[5],Q)),U=str(F(j[8],Q)),policy=str(right),margin=str(F(j[5]-j[8],Q)),
        old_missing_U=str(missing),worst=top,universal=j[10],nodes=j[12],**count),roots,graph
def identity(r):return [sha(raw(r['code'])),digest(LIB),'paid-HP-v1']
def attest(p,alt,r,s,x,arm,priorJ=None):
    rd=Reader(alt,r)
    v=game(p,r,0,x,arm,4,s)
    valid(v,x[0],False)
    if priorJ:assert v['J'][0][2:30]==priorJ[2:30]
    stats,keys,graph=check(rd,s,v,identity(r))
    return stats,v,keys,graph
def replayed(g,ss,j,keys,graph):
    h=j+1
    if h==len(ss):assert any(won(y)and code(y)==g['T'][j][16]for y in keys);return
    k=keys[tuple(ss[h])]
    while h<len(ss):
        a,c,turn,law=graph[k];t=g['T'][h]
        assert t[4]==2 and path(t)==[a] and t[3]==c and t[9]==turn
        if h+1<len(ss):y=tuple(ss[h+1]);assert y in law
        else:
            y,=[z for z in law if won(z)and code(z)==t[16]]
        k=(k[0]-1,k[1]-turn,y);h+=1
def controls():
    lock();out=[];neg=[]
    def reject(fn,why):
        try:fn()
        except (AssertionError,KeyError,ValueError):neg.append(why);return
        raise ValueError('passed '+why)
    with serve(TAG)as p,ref()as alt,old.serve('v35p')as tr:
        for pos in (53,126,313):
            r,s,y=diagnostic(pos)
            u=get(f'controls/{pos}.gz');v=u['a'];j=prior.control(v)
            ss=prior.replay(tr,r,prevkey(pos),v)
            assert s==ss[j]
            z,proof,keys,graph=attest(p,alt,r,s,u['params'],'E',v['J'][-1])
            replayed(v,ss,j,keys,graph)
            out.append(dict(case=str(pos),**z))
            if pos!=126:continue
            mid=get('bench/b/126.gz')
            y,w0,_,_=attest(p,alt,r,s,mid['inp'],'E',mid['v']['J'][0])
            assert F(y['old_missing_U'])>0
            out.append(dict(case='126-partial',**y))
            rd=Reader(alt,r);true=identity(r)
            reject(lambda:check(rd,s,proof,true[:2]+['net']),'target')
            reject(lambda:check(rd,s,proof,[true[0],'modified',true[2]]),'engine')
            j0=proof['J'][0]
            rare=min((g for g in proof['G'] if g[1]==j0[3]),key=lambda g:g[2])
            reject(lambda:check(rd,s,dict(proof,G=[g for g in proof['G']if g!=rare]),true),'rare-drop')
            first=next(iter(graph));damaged=[k for k in proof['V']if (*k[:2],tuple(k[6:]))!=first]
            reject(lambda:check(rd,s,dict(proof,V=damaged),true),'incomplete')
            altered=[(k[:2]+[255]+k[3:]if (*k[:2],tuple(k[6:]))==first else k)for k in proof['V']]
            reject(lambda:check(rd,s,dict(proof,V=altered),true),'illegal')
            assert game(p,r,55,config('R',0),state=s)['T'][0][4]==0
            neg.append('zero-budget')
            def choose(j,x,hp):
                return old.ask(p,r,'native6',[*old.cfg(),j,*(u['params']if j==0 else []),hp,*x])
            top=z['worst']
            assert choose(0,s,top)['T'][0][4]==0
            neg.append('hp-equal')
            v1=choose(0,s,top+1)
            assert v1['T'][0][4]==1
            q=choose(1,s,100)
            assert q.get('F') and q['T'][0][4]==0 and q['T'][0][1:4]==u['b']['T'][j][1:4]
            assert not choose(2,s,100).get('J')
            neg.append('retired-on-miss')
            for seed in (17,98765):
                q=game(p,r,seed,u['params'],log=1,state=s)
                assert q['T'][0][:13]==proof['T'][0][:13] and q['J'][0][:-1]==j0[:-1]
            neg.append('ticket-invariance')
        r,s,y=diagnostic(392);rd=Reader(alt,r)
        deep=[]
        for row in get('controls/missed.gz'):
            x=row['s'];history=[]
            for step in range(8):
                v=game(p,r,0,arms()['mid'],log=2,state=x)
                a=v['T'][0];history.append(dict(s=x,v=v))
                c,d,law=rd.segment(tuple(x),path(a))
                if a[4]==1:
                    z,*_=attest(p,alt,r,x,arms()['mid'],'E',v['J'][0])
                    out.append(dict(case='392-'+str(row['k']),**z));break
                if c or len(law)!=1 or won(next(iter(law))):break
                x=list(next(iter(law)))
            deep.append(dict(k=row['k'],weight=row['weight'],path=history,last=[c,d,len(law)]))
        print([(v['k'],v['weight'],len(v['path']),v['last'],v['path'][-1]['v']['T'][0][:8])for v in deep])
        save('checks/deep.gz',deep)
    print(out,neg);save('checks/negative.json',neg);save('checks/known.json',out)
def approvals():
    lock();rows=get('pool.gz');out=[]
    with serve(TAG)as p,ref()as alt,old.serve('v35p')as tr:
        for pos in range(512):
            q=get(f'math/{pos}.gz');r=rows[q['i']]
            for name,g in q['games'].items():
                arm,var=name.split('-')
                if var not in ('P','H'):continue
                for j in g.get('J',[]):
                    if j[4]!=1:continue
                    ss=prior.replay(tr,r,q['key'],g);s=ss[j[0]]
                    z,v,keys,graph=attest(p,alt,r,s,PROGRAM[var],arm,j)
                    assert path(v['T'][0])==path(g['T'][j[0]])
                    replayed(g,ss,j[0],keys,graph)
                    assert ss[j[0]]==prior.replay(tr,r,q['key'],q['games'][arm+'-B'])[j[0]] or any(u[4]==3 for u in g['T'][:j[0]])
                    out.append(dict(case=f'{pos}-{name}',**z))
                    print(pos,name,z['margin'])
    table('PROOFS.csv',get('checks/known.json')+out)
    print(len(out));save('checks/live.json',out)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
