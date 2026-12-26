"""Single independent reader. Native action replay plus compact / wide support.
No planning calls are made on future observations while executing the tape.
"""
from ctxs import *
from frozen import locked,CFG,ask
import cold4,valid3
def replay(p,u,b,arm,r,v):
    seq,data=replay2.physical(p,r['inp'],v)
    assert sha(raw(seq))==v['fingerprint']and not data['potions']
    row=v['row'];start=row['start'];assert row['tape'][:start]==r['tape']
    check.history(seq[0],r['inp'])
    g=live3.assemble(seq[0]);s=g.init;hp=64;t=16;paths=[];cnt=Counter();pending=[]
    it=iter(row['parts'])
    for j,(f,nf)in enumerate(zip(seq,seq[1:])):
        menu=check.compare(g,s,u.large,f);act=next(a for a,i in menu.items()if i==nf['index'])
        code=live3.encode(g,act)
        state=live3.pack(g,s)
        if j==start:
            assert raw(state)==raw(r['st'])and r['hp']==hp
        if j>=start and not pending:
            pt=next(it);q=pt['quote'];assert pt['at']==j and pt['t']==t and raw(pt['st'])==raw(state) and pt['hp']==hp
            z=ask(b,state,g.mask,CFG[arm],0,t,hp)
            assert z['path']==q['path']and abs(z['estimate']-q['estimate'])<1e-9
            paths.append((j,q['path']));pending=q['path'].split()
            cnt.update(cold_equiv=z['ns'],quotes=1,states_cold=z['states'],edges_warm=q['edges'],hits=q['hits'])
        cost_w=valid3.diff(u,g,s,hp,act)
        y,c,n,d=check.audit_edge(g,s,act,u.large,hp,nf)
        assert cost_w[:2]==[code,c]and n>0 and n<=d
        if j>=start:
            assert live3.WORDS[code]==pending.pop(0)and (code!=14 or hp>3)
            assert row['edges'][j-start]==dict(public=sha(raw(f)),act=act,code=code,c=c,w=n,den=d)
            if hp>c:assert bool(pending)==(code not in (6,13)and y is not None)
            cnt.update(steps=1,support=cost_w[2],paid=c,blood=c if code==14 else 0,draws=int(code==13))
            if code==6:t-=1
        hp-=c;s=y
    assert s is None and next(it,None)is None and hp==r['hp']-v['suffix']==64-data['loss']
    delta=[x-y for x,y in zip(v['after'],v['before'])]
    assert min(delta)>=0 and v['cpu']==sum(delta[1:4])and v['physical']==delta[4]
    cnt.update(cpu=v['cpu'],engine=delta[2],wall=v['wall'],env=delta[4],dead=data['dead'],first=row['parts'][0]['quote']['ns'],
        replans=sum(x['quote']['ns']for x in row['parts'][1:]),states_warm=row['parts'][-1]['quote']['states'])
    return cnt,dict(paths)
def main():
    locked();p=Probe('g3');u=live3.X('x2');b=Engines('curve');rows=[]
    try:
        for j,r in enumerate(read(Zs/'new.gz')):
            cold4.prefix_check(p,u.large,r)
            if j>=8:continue
            y=read(Zs/f'physical/{j}.gz')
            assert y['name']==r['name']
            result=dict(id=r['name'],hp=r['hp']);paths=[]
            for k in ['J','T1']:
                c,m=replay(p,u,b,k,r,y['runs'][k]);paths.append(m)
                result.update({k+'_'+n:v for n,v in c.items()})
            left,right=paths;first=next((x for x in left if left[x]!=right.get(x)),None)
            result.update(first=first if first is not None else '',J_move=left.get(first,''),T1_move=right.get(first,''),
                saved=result['J_paid']-result['T1_paid']if not(result['J_dead']or result['T1_dead'])else '',status='FULL')
            print(j,result['saved'],result['J_move'],result['T1_move'])
            rows.append(result)
    finally:p.close();u.close();b.close()
    table(Ds/'PAIRS.csv',rows)
if __name__=='__main__':main()
