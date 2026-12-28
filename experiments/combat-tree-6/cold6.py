"""Cold trace replay, monotonicity checks, historical service redecision and timing repeat."""
from verify6 import *
def cold():
    z=lock();rows=get('pool.gz');c=Counter();at=elapsed()
    with old.serve('v35p')as tr,old.serve('v1',MODELS)as original:
        for pos,(i,k,key,world,e)in enumerate(z['grid']):
            sample=get(f'math/{pos}.gz');r=rows[i]
            assert [sample[u]for u in ('pos','i','k','key','world','entry')]==[pos,i,k,key,world,e]
            assert r['master']==world and r['entry']==e and key==number('tree6-locked',e,k)
            gs=sample['games']
            assert list(gs)==rotate(labels(i,k),pos)
            for name,g in gs.items():
                arm,variant=name.split('-')
                ss=prior.replay(tr,r,key,g)
                assert len(ss)==len(g['T']) and ss[0]==r['state']
                assert g['B'][0][0]==sum(t[3]for t in g['T']) and g['B'][0][1]==1
                doses=0;turn=1;active=False
                for t,s in zip(g['T'],ss,strict=True):
                    assert code(s)==t[14]and not won(s)and t[7 if variant=='X'else 8]==turn
                    turn+=t[11 if variant=='X'else 9]
                    doses+=sum(a in (82,84,85,86,87,92,94,95,96,97)for a in path(t))
                    if t[4]==1:assert not active;active=True
                    elif t[4]==2:assert active and t[2]==1
                    else:assert not active
                    c['segments']+=1
                assert doses==g['B'][0][-1];c['games']+=1
                if variant=='X':
                    prior.valid(g)
                    h=prior.control(g)
                    assert old.tape(g)[:h]==old.tape(gs['E-B'])[:h]
                    c['legacy']+=1;continue
                if variant in ('B','C'):
                    assert not any(t[4]for t in g['T']) and not g.get('J')
                    if pos%16==0 or (variant=='B'and prior.control(gs[arm+'-P'])!=None):
                        y=old.play(original,r,key,*([0,69]if variant=='C'else CONF[arm]))
                        assert old.tape(y)==old.tape(g)and y['B']==g['B']
                        c['redecision']+=1
                    continue
                baseline=gs[arm+'-B'];x=PROGRAM[variant]
                c['paired']+=1;h=prefix(baseline,g)
                assert old.tape(g)[:h]==old.tape(baseline)[:h]
                assert len(g.get('J',[]))<=x[2]
                for j in g.get('J',[]):
                    c['queries']+=1
                    step=j[0];z0=g['T'][step];assert j[12]<=x[1] and j[20]==0
                    menu=[b for b in g['A6']if b[0]==step]
                    assert j[11]==len(menu)<=x[3] and j[2:5]==[z0[5],z0[6],z0[4]]
                    assert j[5:7]==menu[0][7:9]and j[2]==menu[0][1]
                    for b in menu:
                        assert b[4]*Q<=b[7]<=b[8] and 0<=b[11]<=b[9]
                        if not b[9]or b[11]:assert b[8]==INF
                        else:assert b[8]<INF
                        milestones=[m for m in g.get('M',[])if m[0]==step and m[2]==b[1]]
                        if milestones:
                            assert milestones[-1][3:5]==b[7:9]
                            for a,u in zip(milestones,milestones[1:]):
                                assert a[3]<=u[3]<=u[4]<=a[4] and u[7]<=a[7] and u[8]>=a[8] and u[12]>=a[12]
                                c['updates']+=1
                        c['actions']+=1
                    if j[4]==1:
                        assert variant in ('P','H') and j[8]<j[5]and j[7]==j[3]!=j[2]
                        assert sum(x[3]for x in g['T'][step:])<=j[9]
                        assert next(b for b in menu if b[1]==j[3])[2:5]==z0[1:4]
                        c['proofs']+=1
                    elif j[4]==3:assert variant in ('H','T');c['heuristic']+=1
                    else:
                        assert j[2]==j[3] and z0[1:4]==menu[0][2:5]
                        c['refused']+=1
                assert not g.get('F')
            if pos%128==0:print(pos,c,elapsed()-at)
    print(c);save('checks/math.json',c)
def slow():
    lock();worst={};out=[];rows=get('pool.gz')
    for pos in range(512):
        for n,v in get(f'math/{pos}.gz')['games'].items():worst[n]=max(worst.get(n,(0,0)),(v['wall'],pos))
    with serve(TAG)as p:
        for n,(t,pos)in sorted(worst.items()):
            q=get(f'math/{pos}.gz');r=rows[q['i']]
            y=execute(p,r,q['key'],n);b=q['games'][n]
            assert y['B']==b['B']and old.tape(y)==old.tape(b)
            out.append(dict(name=n,pos=pos,first=t/1e6,isolated=y['wall']/1e6,cpu=y['cpu']/1e6))
    table('SLOW.csv',out);print(out)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
