"""Snapshot independence, on/off fast routing and forced off-sample observations."""
from scope7 import *
def run(tag):
    sub=chosen7();rows=[v for v in sub if v['role']!='transfer']
    data=actual(rows);old={v['key']:v for v in read(Z6/'release.gz')}
    checks=[];benchmarks=[];forced=[]
    with worker7(tag)as u:
        for r in rows:
            f=data[r['entry']]['f']
            why,g=admit(r,f,old[r['key']],u)
            assert g,(r['case'],why)
            s=g.init;menu=compare7(g,s,u,f)
            assert u.call(g,'identity',s)==['combat-math/2/v0.113.0']
            if not g.pp:continue
            # Select drink before selecting a legal, non-representative ordered menu.
            a=next(a for a in menu if ppdrink(s,a));pre=sha(raw([r['key'],list(s),a]))
            den=4896;sample=[816,2448,4080]
            opts=[76,81,75]
            i,d,*y=map(int,u.call(g,'offer',s,a,*opts))
            assert d==den and i not in sample and tuple(y[139:142])==tuple(opts)
            assert u.menu(g,y)==[98,99,100,101]
            def branch(act):
                fee,_,_,total,[(w,t)]=u.step(g,y,act)
                assert total==w==1 and fee==0
                q,rep=u.plan(g,t,2)
                assert q['path'][0]in u.menu(g,t)
                return [t,q['path'],q['value'],q['edges'],len(rep)]
            x1,x2=branch(99),branch(101)
            assert x2==branch(101)and x1==branch(99)
            assert u.menu(g,s)==list(sorted(menu))and x1[0]!=x2[0]
            forced.append([r['case'],pre,a,i,x1[1:],x2[1:]])
        # Paired on identical small deterministic lethal roots. The same
        # Strike is legal before, during and after listener invalidation.
        g=Game7(data[next(r for r in rows if r['case']=='P18')['entry']]['f'])
        t=list(g.init);j=g.names.index('StrikeIronclad')
        t[:3]=[3<<(8*j),0,0];t[3]=16;t[29]=t[161]=t[158]=t[167]=0
        for key in [None,164,159,None]:
            y=t[:]
            if key:y[key]=1 if key==164 else 6
            q=[]
            for m in [0,2,3]:
                v,reps=u.plan(g,y,m)
                assert not v['truncated']
                q.append([v['path'],v['value'],v['hits'],v['fast'],v['edges']])
            assert len({str(v[:2])for v in q})==1 and q[-1][2]==0
            a=4*j+1;fast=int(u.call(g,'route',y,a)[0])
            fee,draw,turn,d,[(w,nexts)]=u.step(g,y,a)
            assert w==d==1 and not fee and not draw
            checks.append([key,fast,q,sha(raw(nexts))])
        assert [v[1]for v in checks]==[1,0,0,1]
        # Binding and installed state use the same card semantics even if
        # the grant lane is retired. Match equal public continuations.
        for index in range(18):
            s=list(g.init);s[29]=29;s[161]=0
            ids=[65+(index+i)%18 for i in range(3)]
            rank,d,*y=map(int,u.call(g,'offer',s,82,*ids))
            _,_,_,_,[(w,t)]=u.step(g,y,98)
            v=view7(g,t);j=t[41]-1
            assert j==len(g.data) and v.data[j]==list(powers7().values())[index]
            assert 88 in u.menu(g,t)
            paid=list(t);paid[41]=0;paid[21]+=v.data[j][2]
            free=u.step(g,t,88)
            ordinary=u.step(g,paid,1+4*j)
            assert free==ordinary
            after=free[-1][0][1]
            assert after[139]==0 and after[41]==0
            # Compare also to a true base table with no dynamic slot.
            v.code=[*g.code];v.code[1]+=1;v.code.extend(canon(v.data[j]))
            paid[139]=0
            assert u.step(v,paid,1+4*j)==free
            assert u.menu(g,after)==u.menu(v,after)
            for act in u.menu(g,after):
                assert u.step(g,after,act)==u.step(v,after,act)
            benchmarks.append([index+1,rank,len(u.menu(g,after)),sha(raw(after))])
    print(len(forced),len(benchmarks),checks)
    save('isolate/'+tag+'.gz',dict(checks=checks,forced=forced,aligned=benchmarks))
if __name__=='__main__':run(sys.argv[1])
