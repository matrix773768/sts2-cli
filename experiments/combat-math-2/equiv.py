"""Independent finite-prefix enumerator on the four primary decks, including unused actions."""
from machine2 import *
from fractions import Fraction
from functools import lru_cache
from collections import defaultdict
def root(lab,w,c,inp):
    f,=lab(**inp);g=Game(f);original=g.init
    edge={};entries=[];full=defaultdict(list);canonical=defaultdict(list)
    @lru_cache(None)
    def actions(s):
        a=tuple(w.menu(g,s));assert list(a)==c.menu(g,s)
        return a
    @lru_cache(None)
    def step(s,a):
        x=w.step(g,s,a);assert x==c.step(g,s,a)
        z,n,end,d,branches=x
        assert sum(p for p,_ in branches)==d and all(p>0 for p,_ in branches)
        return z,n,end,d,branches
    def simple(a):return a>0 and g.data[(a-1)//4][0]in (0,1)
    def group(s,opts):
        clean=[a for a in opts if simple(a)]
        if len(clean)<2 or s[21]<2:return False
        for a in clean:
            k,j=divmod(a-1,4)
            if not g.data[k][3]:continue
            raw=g.data[k][3]+s[20];each=raw*(3 if s[9+j]else 2)//2
            if s[3+j]<=each*min(s[21],s[0]>>(8*k)&255):return False
        return True
    def visit(s,path,price,previous,method):
        opts=actions(s);allow=previous>0 or group(s,opts)
        for a in opts:
            if method and allow and simple(a)and a<previous:continue
            cost,n,end,d,rows=step(s,a)
            route=path+(a,)
            if end or n or not any(rows[0][1][3:6]):
                hist=defaultdict(Fraction)
                for wt,y in rows:hist[y]+=Fraction(wt,d)
                key=(cost+price,end,n,tuple(sorted(hist.items())))
                target=canonical if method else full
                target[key].append(route)
            else:
                assert len(rows)==1
                visit(rows[0][1],route,price+cost,a if allow and simple(a)else 0,method)
    for method in (False,True):visit(original,(),0,0,method)
    assert full.keys()==canonical.keys()
    witnesses=[]
    for key,paths in full.items():
        assert set(canonical[key])<=set(paths)
        total,turn,draw,mass=key
        assert sum(v for _,v in mass)==1
        dist=[[list(map(str,s)),f.numerator,f.denominator]for s,f in mass]
        record=dict(cost=total,turn=turn,draw=draw,distribution=dist,alternatives=paths,reps=canonical[key],native=[])
        for path in paths:
            before,=lab(**inp);s=g.init;tape=[];price=0
            for a in path:
                menu=check.compare(g,s,w,before);idx=menu[a];tape.append(idx)
                after,=lab(actions=[idx])
                y,p,wt,d=check.audit_edge(g,s,a,w,before['board']['hp'],after)
                price+=p;s=y;before=after
            assert price==total and (s is None or dict(mass)[s]==Fraction(wt,d))
            record['native'].append([path,tape,wt,d,sha(raw(before))])
        witnesses.append(record)
    f1=quote(w,f);f2=quote(c,f)
    assert signature(f1['answer'])==signature(f2['answer']) and 'act'in f1['answer']
    for change in ('rng','order'):
        v,=lab(**inp,change=change);assert v==f
        z=quote(c,v)['answer']
        assert signature(f2['answer'])==signature(z) and all(z[k]==f2['answer'][k]for k in ('nodes','memo','edges'))
    return dict(inp=inp,frame=f,orig=sum(map(len,full.values())),left=sum(map(len,canonical.values())),
                unique=len(full),chosen=f2['answer'],witnesses=witnesses,states=actions.cache_info().currsize)
def legacy():
    import bridge1,edges1
    for mod,main,file in [(edges1,'run','edges'),(bridge1,'main','bridge')]:
        fn=inspect.getsource(getattr(mod,main));env=dict(vars(mod),Wide=lambda tag:Unit('fast'),put1=lambda p,data:save('qa/'+Path(p).name,data))
        exec(fn,env);env[main]()
def controls(lab,w):
    proof={};seeds=iter(domain('diagnostic')[220:])
    for k,add,pair in [('vulnerable',[],('Bash','StrikeIronclad')),('rage',['RageCard'],('RageCard','StrikeIronclad'))]:
        for s in seeds:
            inp=case(s,4,add);f,=lab(**inp);g=Game(f)
            menu=check.compare(g,g.init,w,f)
            if not all(any(g.label(a).startswith(n)for a in menu)for n in pair):continue
            record=[]
            for order in (pair,pair[::-1]):
                before,=lab(**inp);z=g.init;prefix=[]
                for name in order:
                    moves=check.compare(g,z,w,before)
                    a=next(a for a in moves if g.label(a).startswith(name));idx=moves[a]
                    prefix.append(idx);nf,=lab(actions=[idx]);z,paid,wt,d=check.audit_edge(g,z,a,w,64,nf);before=nf
                record.append(dict(order=order,tape=prefix,block=z[22],enemy=z[3],state=list(map(str,z)),hash=sha(raw(before))))
            assert record[0]['block'if k=='rage'else'enemy']!=record[1]['block'if k=='rage'else'enemy']
            proof[k]=dict(input=inp,paths=record);break
    for s in seeds:
        inp=case(s,0,['ShrugItOff','ShrugItOff+']);f,=lab(**inp);g=Game(f);st=list(g.init)
        slots=[k for k,(i,u)in enumerate(g.tags)if i==7]
        assert len(slots)==2
        if not all(st[0]>>(8*k)&255 for k in slots):continue
        before=st[0]
        for j in range(16):
            while st[1]>>(8*j)&255 and sum(st[0].to_bytes(16,'little'))<10:
                st[0]+=1<<(8*j);st[1]-=1<<(8*j)
        assert sum(st[0].to_bytes(16,'little'))==10
        guards=[]
        for j in slots:
            a=1+4*j
            _,n,_,d,rows=w.step(g,st,a)
            assert n==1 and all(sum(y[0].to_bytes(16,'little'))==10 for _,y in rows)
            guards.append(rows[0][1][22])
        assert len(set(guards))==2
        proof['ten']=dict(inp=inp,state=list(map(str,st)),guards=guards);break
    for name,flag in [('fan',47),('phase_threshold',0),('copy',38)]:
        g=Game(f);z=list(g.init)
        if name=='phase_threshold':
            import re
            code=(Z2/'build/fast/code.rs').read_text()
            flag=int(re.search(r'const SHRIEK:usize=(\d+)',code)[1])
        z[3+flag]=1
        if name=='copy':
            j=next(j for j in range(len(g.data))if z[0]>>(8*j)&255);z[41]=j+1
        q=w.solve(g,z,1,mode=3,limit=120000,cap=90000)
        assert 'act'in q and w.last()[29]==0
        proof[name]=flag
    assert len(proof)==6
    save('qa/negative.gz',proof)
def main():
    lab=Probe('g3');w=Unit('full');c=Unit('proof');rows=[]
    try:
        for j,s in enumerate(domain('diagnostic')[:4]):
            for k in range(4):rows.append(root(lab,w,c,req(s,ORDER[j],k)))
        for s in domain('diagnostic')[10:200]:
            inp=req(s,0,0);f,=lab(**inp)
            if Counter(x['kind']for x in f['board']['hand'])=={'StrikeIronclad':3,'DefendIronclad':2}:
                r=root(lab,w,c,inp);assert (r['orig'],r['left'])==(14,9);rows.append(r);break
        assert len(rows)==17
        print('paths',[(r['orig'],r['left'],r['unique'])for r in rows],flush=True)
        save('qa/allpaths.gz',rows)
        controls(lab,c)
    finally:lab.close();w.close();c.close()
if __name__=='__main__':
    if len(sys.argv)>1:legacy()
    else:main()
