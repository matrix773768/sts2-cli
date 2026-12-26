"""Boundary regressions on public states. Synthetic mutations never count as fights."""
from qa1 import *
from pair import Candidate
from trial import opening
def run():
    lab=Probe('g3');math=Wide('w4')
    results={}
    seq=pool1('diag')[820:980]
    def expect_error(fun):
        try:fun()
        except (AssertionError,KeyError,ValueError,IndexError):return
        raise RuntimeError('negative accepted')
    for s in seq:
        inp=case(s,0,['Bloodletting','ShrugItOff']);f=lab(**inp)[0]
        g=Game(f);st=g.init;hp=f['board']['hp'];prefix=[]
        while st[21] and (acts:=check.compare(g,st,math,f)):
            ids=[a for a in acts if a and g.data[(a-1)//4][0]in (0,1,2)]
            if not ids:break
            a=max(ids,key=lambda a:g.data[(a-1)//4][2])
            prefix.append(acts[a]);f,=lab(actions=[prefix[-1]])
            st,_,_,_=check.audit_edge(g,st,a,math,hp,f)
        if st[21]!=0:continue
        acts=check.compare(g,st,math,f)
        if len(acts)==1:continue
        [a]=[a for a in acts if a!=0];assert g.label(a)=='Bloodletting'
        nf,=lab(actions=[acts[a]])
        u,paid,w,d=check.audit_edge(g,st,a,math,hp,nf)
        assert u[21]==2 and paid==3 and w==d
        results['zero_energy']=[inp,prefix,acts[a],nf['paid']]
        # Independent cache identity: same visible hand, other play costs -> different menu.
        z=list(st);z[21]=1
        k=next(k for k in range(len(g.data))if st[0]>>(8*k)&255 and g.data[k][0]in (0,1,7))if any(st[0]>>(8*k)&255 and g.data[k][0]in (0,1,7)for k in range(len(g.data)))else None
        if k is not None:
            assert any(1+4*k<=a<5+4*k for a in math.menu(g,z))
            results['cost']=True
            break
    assert results['cost']
    for s in seq:
        inp=case(s,0,['Headbutt','ShrugItOff'])
        f=lab(**inp)[0];g=Game(f);st=g.init
        deck=[j for j in range(len(g.data))if st[1]>>(8*j)&255]
        opts=[a for a in math.menu(g,st)if a and g.label(a)=='ShrugItOff']
        if len(deck)<2 or not opts:continue
        hands=[]
        for k in deck[:2]:
            v=list(st);v[26]=k+1
            _,_,_,den,[(mass,w)]=math.step(g,v,opts[0])
            assert den==mass and w[26]==0
            hands.append(str(w[0]))
        assert len(set(hands))==2
        results['order']=hands
        # Distinct public modifications on copies are retained as different lanes.
        dup=next(j for j in range(len(g.data)) if g.tags[j][0]==0)
        x=list(st);x[0]=2<<(8*dup);x[21]=0;x[41]=dup+1
        assert 88 in math.menu(g,x) and (1+4*dup) not in math.menu(g,x)
        x[21]=1
        assert {88,1+4*dup}<=set(math.menu(g,x))
        results['duplicate_cost']=True
        break
    f=lab(**case(seq[1],4,['TwinStrike']))[0]
    g=Game(f);st=list(g.init)
    prices=[]
    for m in [0,1]:
        st[15]=m
        prices.append(math.step(g,st,0)[0])
    assert prices==[10,16]
    results['intent']=prices
    for r in read(M/'qa/full.gz')['rows']:
        if r['family']!='draw':continue
        row=r['course']
        if not row['states'][-1]['label'].startswith('Pommel'):continue
        q=lab(**r['inp'],actions=row['tape']);assert 'board'not in q[-1]and q[-1]['settled']
        g=Game(q[0]);x=row['states'][-1]
        cost,draw,turn,d,branches=math.step(g,list(map(int,x['state'])),x['action'])
        assert draw==0 and len(branches)==1
        results['kill_interrupt']=[r['s'],len(q)-1];break
    assert 'kill_interrupt'in results
    f=lab(**case(seq[3],0,['Bash']))[0]
    f['deck'][9]['enchantments']=[['Sown',1]]
    expect_error(lambda:Game(f))
    results['duplicate_sown_denied']=True
    # Verify conditional support for a fully exhausted bag. The card drawing cannot draw itself.
    for s in seq:
        f=lab(**case(s,0,['ShrugItOff']))[0];g=Game(f);st=list(g.init)
        chosen=[a for a in math.menu(g,st)if a and g.label(a)=='ShrugItOff']
        if not chosen:continue
        st[2]=st[1];st[1]=0
        _,_,_,d,v=math.step(g,st,chosen[0]);j=(chosen[0]-1)//4
        assert all(not (x[0]>>(8*j))&255 and x[2]==1<<(8*j)for w,x in v)
        results['reshuffle']=[d,len(v)];break
    assert 'reshuffle'in results
    lab.close();math.close()
    put1('qa/edges.json',results);print(results)
if __name__=='__main__':run()
