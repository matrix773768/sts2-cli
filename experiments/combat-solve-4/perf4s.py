from freeze4s import *
from machine2 import meter
import statistics
def timed(u,fn,reps):
    a=clock2(u);n=0
    for _ in range(reps):n+=fn()
    v=cost2(a,clock2(u))
    return dict(**{k:v[k]for k in ('wall','cpu')},units=n,reps=reps,worker=v['after'][2]-v['before'][2])
def startup(old,g):
    t=time.perf_counter_ns()
    u=U3('prod')if old else Engine('candidate')
    try:u.menu(g,g.init);return time.perf_counter_ns()-t
    finally:u.close()
def perf():
    sub=locked()[:6];data=actual(sub);lab=Host()
    old=U3('prod');new=Engine('candidate');tests=[];micro=[];starts=[]
    try:
        frames=[]
        for i,r in enumerate(sub):
            k=r['rank'];z=read(Z3s/f'run/{k}.gz')['D'];g=Extended(data[r['entry']]['f']);states=z['states']
            for j,t in enumerate(states):
                s=tuple(map(int,t['state']));a=t['action']
                assert old.menu(g,s)==new.menu(g,s)
                assert old.step(g,s,a)==new.step(g,s,a)
                if j==0 or t['label'].split(':')[0] in ('SwordBoomerang','RipAndTear') or (s[79]==1 and not a) or s[27]:
                    for rep in range(3):
                        vals=list(map(float,new.call(g,'bench',s,a,20000)))
                        micro.append(dict(case=REG[i],j=j,name=t['label'],rep=rep,**dict(zip(['copy','menu','step','cache','expand'],vals,strict=True))))
            j=0;roots=[]
            for q in z['quotes']:
                s=tuple(map(int,states[j]['state']))
                p1,m1=old.plan(g,s,1);p2,m2=new.plan(g,s,1)
                assert dict(p1,ns=0)==dict(p2,ns=0)=={**{k:v for k,v in q.items()if k!='real_outside'},'ns':0}and m1==m2
                roots.append(s);j+=len(q['path'])
            frames.append((r,g,states,roots))
        for j in range(4):
            for tag,u in ([('old',old),('new',new)][::(-1)**j]):
                starts.append(dict(order=j,arm=tag,wall=startup(tag=='old',frames[0][1])))
                def quote():
                    return sum(u.plan(g,s,1)[0]['edges']for _,g,_,roots in frames for s in roots)
                def tape():
                    n=0
                    for _,g,states,_ in frames:
                        for t in states:
                            s=tuple(map(int,t['state']))
                            u.menu(g,s);n+=len(u.step(g,s,t['action'])[-1])
                    return n
                tests.append(dict(order=j,arm=tag,measure='tape',**timed(u,tape,5)))
                tests.append(dict(order=j,arm=tag,measure='quote',**timed(u,quote,3)))
                for r,g,states,_ in frames:
                    x=data[r['entry']];z=record(lab,u,r,x,1)
                    same(z,read(Z3s/f"run/{r['rank']}.gz")['D'])
                    tests.append(dict(order=j,arm=tag,measure='combat',case=r['rank'],wall=z['wall'],cpu=z['cpu'],
                        worker=z['after'][2]-z['before'][2],physical=z['physical'],reps=1,units=len(states)))
                print(j,tag,sum(e['cpu']for e in tests if e['order']==j and e['arm']==tag)/1e6)
        put4s('perf.gz',dict(start=starts,micro=micro,tests=tests))
    finally:lab.close();old.close();new.close()
if __name__=='__main__':perf()
