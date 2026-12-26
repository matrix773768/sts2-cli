"""Paired timing-of-use and search depth ablations. All offers are
integrated by rank-independent probability before a release commitment."""
from blade5 import *
from resource5 import ram
def after(g,y,m,mode):
    r,b,c=g.units(1,y)
    q=m.solve(g,y,1,mode,4800000,355000)
    if 'lo'not in q:raise ValueError(q)
    if mode==0:
        out=m.call(g,'inspect',y,1,r,b,c,650000,650000,0,'-')
        assert out[0]!='stop' and str(Fraction(int(out[0],16),int(out[1],16)))==q['lo']
    return Fraction(q['lo'])
def forced(g,s,m,moves,mode):
    choices={}
    for a in moves:
        cost,_,turn,den,opts=m.step(g,s,a)
        assert not turn and sum(w for w,_ in opts)==den
        value=Fraction(cost)
        for w,y in opts:
            if any(y[3:6])or y[60]:value+=Fraction(w,den)*after(g,y,m,mode)
        choices[a]=value
    return min(choices.items(),key=lambda q:(q[1],q[0])),{str(a):str(v)for a,v in choices.items()}
def decision(root,g,s,tally,m,mode):
    cards=choose5.static_cards('AttackPotion')
    refuse=after(g,s,m,mode)
    values={};targets={}
    for name,attack in sorted(cards.items()):
        ng,ns,slot=remap(root,g,s,attack,tally)
        direct=set([88,89,90,93]if ns[41]else [1+4*slot])
        enabled=sorted(direct&set(m.menu(ng,ns)))
        assert enabled,name
        (act,val),allmoves=forced(ng,ns,m,enabled,mode)
        targets[name]=[act,allmoves];values[name]=val
    assert len(values)==33
    expected=sum(values.values())/33
    return expected<refuse,dict(refuse=str(refuse),mean=str(expected),outcomes={k:str(v)for k,v in values.items()},targets=targets)
def arm(breadth,gate,rank,ver):
    # The decision is made only once, at the first legal opportunity.
    pending=True
    def select(root,g,s,t,m):
        nonlocal pending
        if not pending:return False,None
        pending=False
        if gate in ('never','force'):return gate=='force',None
        return decision(root,g,s,t,m,3)
    def aim(g,s,m,moves,n,opening):
        if opening and gate=='quote':
            (a,v),row=forced(g,s,m,moves,3)
            return a,row
        if opening or breadth=='one':return decide(g,s,m,moves,n,None)
        return wider(g,s,m,moves,n)
    lab=Probe('g3');m=Machine(ver);a=stamp(m)
    try:run=handoff(lab,m,prefix(rank),rule=select,agent=aim);b=stamp(m)
    finally:m.close();lab.close()
    return run,dict(peak=b[2],cpu=b[1]-a[1],wall=b[0]-a[0])
def strip(x):
    if isinstance(x,list):return [strip(a)for a in x]
    if isinstance(x,dict):return {k:strip(v)for k,v in x.items()if k not in ('ns','solve_ns','wall','cpu','peak')}
    return x
def run(tag,ver):
    totals=[]
    for breadth,gate,k in itertools.product(['one','deep'],['never','force','quote'],BLADE):
        dest=J/f'blade/{tag}/{k}-{breadth}-{gate}.gz'
        if not dest.exists():
            a,x=arm(breadth,gate,k,ver);b,y=arm(breadth,gate,k,ver)
            assert strip(a)==strip(b)
            store(dest,dict(ver=ver,rank=k,breadth=breadth,gate=gate,log=a,cold=b,measure=x,second=y,at=now()))
        v=read(dest);w=v['log']
        check=next((o['gate']for o in w['events']if o.get('gate')),{})
        r=dict(root=k,depth=breadth,gate=gate,generated=w['offer'],loss=w['paid'],dead=w['dead'],steps=len(w['events']),wall_ms=v['measure']['wall']/1e6,
               hold=check.get('refuse',''),activate=check.get('mean',''))
        totals.append(r)
        print(k,breadth,gate,w['offer'],r['loss'],r['dead'],r['wall_ms'],now(),flush=True)
    sheet('SIGNAL',totals)
def steps(tag,ver):
    for k in BLADE:
        a=read(J/f'blade/{tag}/{k}-one-force.gz')['log']['branch']
        root=a['root'];s=tuple(map(int,a['state']))
        m=Machine(ver)
        try:prefer,detail=decision(root,Game(root),s,a['track'],m,0)
        finally:m.close()
        store(f'blade/{tag}/physical-{k}.json',dict(detail=detail,at=now(),source=sha(raw(a))))
        print(k,detail['refuse'],float(Fraction(detail['mean'])),prefer,now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='run':run(sys.argv[2],sys.argv[3])
    if sys.argv[1]=='read':steps(sys.argv[2],sys.argv[3])
