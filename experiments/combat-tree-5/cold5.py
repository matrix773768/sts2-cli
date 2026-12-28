"""Cold replay in archived v35p, physical enumeration via SOLVE driver, no optimized hash equality."""
from witness5 import *
from series5 import lock,NAMES,cond,runone
def code(s):
    b=b''.join(int(x).to_bytes(16,'little')for x in s[:3])+int(384).to_bytes(8,'little')+bytes(s[3:])
    h=0;mask=(1<<64)-1
    for i in range(0,len(b),8):h=((h<<9 | h>>55)^int.from_bytes(b[i:i+8],'little'))*0x9e3779b97f4a7c15&mask
    return h
def mask(m,s,turn):
    if turn<2 or len(m.menu(s))<2:return 0
    y=[s[k]for k in (3,4,5,60,236)]
    n=sum(x>0 for x in y)
    mix=sum(x>0 for x in int(s[1]).to_bytes(16,'little'))
    return 4+int(n==1)+2*int(sum(y)+5*max(0,n-1)+2*max(0,mix-6)<=36)
def cold():
    z=lock();c=Counter();start=elapsed()
    with old.serve('v35p')as tr,ref()as alt,serve()as independent:
        for ix,r in enumerate(group('test')):
            a=Reader(alt,r)
            for cond0 in range(4):
                pos=4*ix+cond0
                q=get(f'math/{pos}.gz')
                assert [ix,cond0,q['ticket'],q['world'],q['entry']]==z['roster']['test'][pos]
                oldgames=ro(f'test/{pos}.gz')['games']
                vv=q['games']
                assert set(vv)==set(cond(ix,cond0))
                for name,v in vv.items():
                    family,typ=name.split('-')
                    if typ=='78':
                        x=old.ask(tr,r,'trace',[q['ticket'],*sum(old.tape(v),[])])
                        assert x['C']==[[u[3],u[22]]for u in v['T']] and x['B']==[v['B'][0][1:3]]
                        c['equal_time']+=1;continue
                    states=replay(tr,r,q['ticket'],v)
                    assert old.check(v)
                    if typ=='B':
                        t=oldgames[NAMES[family]]
                        assert v['B']==t['B']and old.tape(v)==old.tape(t)
                        for h,u in zip(v['T'],t['T'],strict=True):
                            assert h[3]==u[3] and h[8:10]==u[4:6]and h[14:17]==[u[25],u[22],u[17]]
                        c['historical']+=1
                    else:
                        base=vv[family+'-B']
                        j=control(v)
                        assert old.tape(base)[:j]==old.tape(v)[:j]
                        assert flat(base)[:sum(u[2]for u in v['T'][:j])]==sum((path(u)for u in v['T'][:j]),[])
                        if j is None:assert v['B']==base['B']
                        tries=4 if typ=='Y'else 3
                        tests=[h[0]for h in base['T']if h[5]&(4 if typ=='Y'else 2)][:tries]
                        js=v.get('J',[])
                        assert [x[0]for x in js]==[h for h in tests if j is None or h<=j]
                        assert sum(t[7]for t in js)<=11500*tries
                        assert all(x[2]in (0,3,4)for x in js)
                        for e in js:
                            jj=e[0];f=[y for y in v['R']if y[0]==jj]
                            assert len(f)<=3 and f[-1][20:23]==e[3:6]and sum(y[9]for y in f)==e[7]
                            assert f[-1][19]==0
                            assert e[3]==max(y[2]for y in f) and e[4]==min(y[3]for y in f)
                            if e[2]==0:
                                assert jj==j and e[4]<INF and e[4]-e[3]<=(Q//4 if typ=='Y'else 0)
                                assert sum(b[3]for b in v['T'][j:])<=e[6]
                                assert f[e[9]-1][4]==v['T'][j][1]
                                c['take']+=1
                            else:c['reject']+=1
                    turn=1;doses=0
                    for j,(u,s) in enumerate(zip(v['T'],states,strict=True)):
                        assert not won(s) and u[7]==turn and code(s)==u[14]
                        turn+=u[11]
                        doses+=sum(x in (82,84,85,86,87,92,94,95,96,97)for x in path(u))
                        if u[4]!=2:assert u[5]==mask(a,s,u[7])
                        if u[4]:
                            assert u[2]==1 and u[4] in (1,2)
                            fee,draw,t,d,law=a.step(tuple(s),u[1])
                            assert (u[3],u[12],u[11])==(fee,draw,t)
                            if j+1<len(states):
                                assert tuple(states[j+1])in law
                                assert (u[10]>1)==(len(law)>1)
                            else:
                                actual=[x for x in law if code(x)==u[16]]
                                assert len(actual)==1 and won(actual[0])
                                if not all(won(x)for x in law):
                                    # Victory here does not imply all outcomes win on this atom.
                                    h=control(v)
                                    result=band(independent,r,states[h],len([x for x in v['R']if x[0]==h]),1)
                                    ok=a.inspect(states[h],result)
                                    assert ok['worst']==v['K'][0][5]
                                    c['conditional_last']+=1
                                    save(f'checks/mixed-{pos}-{name}.gz',dict(v=result,ok=ok,at=h,
                                         den=d,missing_win=sum(w for x,w in law.items()if not won(x)),real=law[actual[0]]))
                            c['physical_rows']+=len(law);c['witness_actions']+=1
                        c['segments']+=1
                    assert doses==v['B'][0][-1]
                    c['games']+=1
            if ix%32==0:print(ix,elapsed()-start,c)
    print(c);save('checks/math.json',c)
def slow():
    lock();worst={};out=[]
    for j in range(512):
        for n,v in get(f'math/{j}.gz')['games'].items():worst[n]=max(worst.get(n,(0,0)),(v['wall'],j))
    with serve()as p:
        for n,(t,j)in worst.items():
            q=get(f'math/{j}.gz');r=group('test')[q['i']]
            y=runone(p,r,q['ticket'],n)
            b=q['games'][n]
            assert y['B']==b['B']and old.tape(y)==old.tape(b)
            out.append(dict(name=n,pos=j,first=t/1e6,isolated=y['wall']/1e6))
    table('SLOW.csv',out);print(out)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
