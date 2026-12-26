from batch_s5 import *
from fractions import Fraction
from fixed_s5 import BoundGame,fixed
def hand_tickets(g,s,a,u):
    # Cinder discards itself and exhausts one other card. Count physical
    # instances independently, then collapse on the observed remaining hand.
    bits=s[0]-(1<<(8*((a-1)//4)))
    physical=[j for j in range(len(g.tags))for _ in range(bits>>(8*j)&255)]
    exp=Counter(bits-(1<<(8*j))for j in physical)
    _,_,_,d,rows=u.step(g,s,a);got=Counter()
    for n,t in rows:got[t[0]]+=Fraction(n,d)
    assert sum(got.values())==1 and got=={b:Fraction(q,len(physical))for b,q in exp.items()}
    return [d,sorted(exp.values())]
def synthetic(u):
    p=Probe('g3');out=[]
    try:
        for adds in (['Cinder','Anger','Headbutt','BattleTrance'],['Cinder+','Anger','Anger','BattleTrance'],['StampedeCard','Headbutt'],['Rampage','Rampage']):
            for seed in domain('diagnostic')[:100]:
                inp=case(seed,7,adds);f,=p(**inp)
                if adds[0].startswith('Cinder') and not any(c['kind']=='Cinder'for c in f['board']['hand']):continue
                a,g=fixed(f,u);reason=a['blocks']
                t=dict(inp=inp,reason=reason,add=adds)
                if adds[0]=='StampedeCard':assert 'auto.resume'in reason
                elif adds[0]=='Rampage':assert 'growth.slot'in reason
                else:
                    assert not reason,reason
                    s=g.init;menu=check.compare(g,s,u,f);values=[]
                    for act,idx in menu.items():
                        if not 1<=act<=64 or g.tags[(act-1)//4][0]!=42:continue
                        weights=hand_tickets(g,s,act,u)
                        nf=p(**inp,actions=[idx])[-1]
                        y,c,w,d=check.audit_edge(g,s,act,u,f['board']['hp'],nf)
                        assert y is not None
                        check.compare(g,y,u,nf)
                        values.append([act,idx,weights,w,d,sha(raw(nf))])
                    assert len(values)==2
                    t['values']=values
                print(adds,reason,t.get('values',[])[:1]);out.append(t);break
            else:raise AssertionError(adds)
    finally:p.close()
    return out
def potions(u):
    lab=Host();sub=[r for r in panel()if r['target']=='pair.codec'and r['role']=='debug']
    data=actual(sub);out=[]
    try:
        for r in sub:
            x=data[r['entry']];lab.load(x,r)
            g=BoundGame(x['f']);s=g.init
            def walk(f,s,path):
                menu=check.compare(g,s,u,f)
                for act,idx in menu.items():
                    if act not in (82,83,84,85,86,87,91,92,94,95,96,97):continue
                    tape=path+[idx];nf=lab(**x['request'],actions=tape)[-1]
                    y,c,w,d=check.audit_edge(g,s,act,u,f['board']['hp'],nf)
                    out.append(dict(case=r['case'],tape=tape,act=act,w=w,d=d,price=c,kind=f['detail'][idx],after=sha(raw(nf))))
                    if y is not None:
                        check.compare(g,y,u,nf)
                        if not path:walk(nf,y,tape)
            walk(x['f'],s,[])
            print(r['case'],len(out))
    finally:lab.close()
    return out
def test(tag):
    auth4()
    with service(tag)as u:
        a=synthetic(u);b=potions(u)
        save('controls-'+tag+'.gz',dict(synthetic=a,items=b))
if __name__=='__main__':test(sys.argv[1])
