"""Check witness inequalities using physical slots and alternate replay of the frozen chooser."""
from run7 import *
def word(u,n):return list(u.to_bytes(n,'little'))
def reported(v):
    a=v['J7'][-1]
    return {k:a[i] for i,k in [(1,'phase'),(2,'source'),(15,'lo'),(16,'hi'),(17,'tail'),(18,'use')]}
def root(base,r,s,b=58,m=0):
    v=old.play(base,r,0,m,b,flags=9,state=list(s))
    z=old.roots(v)[0];assert z['s']==list(s)
    return z
def compact(v):
    return dict(J=v['J7'][-1],edges=len(v.get('V',[])),forced=len(v.get('Y',[])),
             chosen=[v['T'][0][1],v['T'][0][2],v['T'][0][3]])
def replay(s,x,rootkey,v,h,states):
    assert tuple(states[h])==s
    k=rootkey
    for i,z in enumerate(v['K7'],h):
        y=tuple(states[i+1])if i+1<len(states)else None
        assert (z[0],tuple(z[1:3]),tuple(states[i]))==(i,k[:2],k[2])
        a,c,turn,d,law=x.graph[k]
        assert tuple(z[3:])==x.d[k] and v['T'][i][1:4]==[a,1,c] and (v['T'][i][8]==turn)
        if y is None:
            assert all(won(w)for w in law)
        else:
            assert y in law and not won(y)
            k=(k[0]-1,k[1]-turn,y)
        x.count['follow']+=1
def inspect(base,rd,s,v,params,b,m,allrows,legacy=False,real=None):
    j=v['J7'][-1];s=tuple(s)
    assert j[2]in (1,3,4,5) and j[17]<j[24] and not won(s)
    x=Read(rd,v,allrows,legacy);c=x.count;kk=(j[19],j[20],s)
    value,worst,pots=x.upper(kk)
    assert x.d[kk][2]==j[16] and (worst,pots)==tuple(j[17:19]) and j[16]>=Q*value>=j[15]
    assert v['T'][0][1:4]==[x.graph[kk][0],1,x.graph[kk][1]]
    if real:replay(s,x,kk,*real)
    if j[2]in (3,4):
        assert j[15]==j[16] and (j[18]==0 or params[10+j[1]]>=3)
    oldc=adv=0;decision=None
    def best(y):
        k=max(((12+2*i,i,y)for i in range(4)),key=lambda k:x.d.get(k,(0,0))[1])
        return x.lower(k)
    checked={}
    def step(y,a,n,paid):
        o=root(base,rd.r,y,b,m);c['v1']+=1
        assert [o['path'],o['l'],o['c']]==[a,n,paid]
        charge,d,law=rd.segment(y,word(a,n))
        assert charge==paid and d==sum(law.values())
        c['dealt']+=len(law)
        return charge,d,law,o
    if allrows:assert best(s)==j[15]
    else:assert j[15]==0 and j[2]in (3,4)
    if j[1]:
        cost,d,law,decision=step(s,*j[6:9])
        if j[13]:assert (d,len(law))==tuple(j[13:15])
        oldc=cost*Q+sum(w*best(y)for y,w in law.items())//d
        assert j[10]<=oldc
        index={tuple(row[4:]):tuple(row[:4]) for row in v.get('Y',[])}
        assert len(index)==j[23]<=params[7]
        for y,(_,a,n,pay)in index.items():checked[y]=step(y,a,n,pay)[:3]
        @lru_cache(None)
        def down(y,levels):
            floor=best(y)
            if levels and y in checked:
                fee,den,sub=checked[y]
                return max(floor,fee*Q+sum(k*down(n,levels-1)for n,k in sub.items())//den)
            return floor
        adv=cost*Q+sum(w*down(y,params[6])for y,w in law.items())//d
        down.cache_clear()
        assert j[11]<=adv
        if j[2]in (1,5):
            assert adv>=j[11]>j[16]>=value*Q and (j[2]==5 or oldc>=j[10]>j[16])
    fst=x.graph[kk][0]
    out=dict(value=str(value),worst=worst,resource=pots,counts=c,baseline_L=ratio(j[10]),fixed_L=ratio(j[11]),low=ratio(j[15]),
       actual_first=fst,alt_L=ratio(oldc),alt_fixed=ratio(adv),tree_first='',initial_in_menu='',guarantee=str(F(j[11]-j[16],Q))if j[2]in(1,5)else '0')
    if decision:
        out['tree_first']=decision['path']&255
        out['initial_in_menu']=int(any(a[19]&255==fst for a in decision['a']))
        out['in_menu']=int(any(equals(x,kk,word(a[19],a[20]))for a in decision['a']))
    x.finish()
    return out
def equals(x,k,steps):
    for i,a in enumerate(steps):
        if k not in x.graph:return False
        act,c,t,d,law=x.graph[k]
        if act!=a:return False
        if i==len(steps)-1:return True
        if len(law)!=1 or t:return False
        k=(k[0]-1,k[1],next(iter(law)))
    return True
def confirm(p,base,alt,r,s,params,b,m,j,real=None,legacy=False):
    z=list(params);z[1-j[1]]=0
    level=3 if j[1] or j[16] else 2
    if j[24]!=(1<<32)-1:
        v=ask(p,r,'native7',[*old.cfg(m,b),0,*z,j[24],*s])
        # Native request intentionally has no dump. Re-run the same phase off-line.
        assert v['J7'][-1][6:]==j[6:]
    v=game(p,r,0,z,b,m,level,s=s,turn=j[4]);q=v['J7'][-1]
    assert q[1:5]+q[6:24]==j[1:5]+j[6:24]
    v['J7'][-1][-1]=j[24]
    return inspect(base,Reader(alt,r),s,v,z,b,m,level==3,legacy,real)
def examples_check(tag):
    pins();a=[];count=Counter()
    with serve(tag)as p,ref()as alt,old.serve('v1',MODELS)as base:
        for lab,r,s,b,_ in diag():
            if not lab.startswith('392-')and not lab.startswith('dev'):continue
            for name,z in samples().items():
                if name not in ('fix','stronger','cheap','early','joint'):continue
                v=game(p,r,1,z,b,s=s)
                if take(v)==None:continue
                j=v['J7'][-1]
                t=confirm(p,base,alt,r,s,z,b,0,j,legacy=tag in ('a','b'))
                count.update(t['counts']);a.append(dict(case=lab,name=name,src=j[2],detail=t))
                print(lab,name,j[2],t['value'],t['guarantee'],t['counts']['legal'])
    save(f'check/examples-{tag}.gz',dict(ct=count,records=a))
    print(count)
if __name__=='__main__':examples_check(sys.argv[1])
