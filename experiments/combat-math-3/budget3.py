from ablate3 import *
from live3 import X
def main():
    u=Engine('diag');x=X('x2');trials=[]
    for s in (955071,954421,959483):
        r=read(Z3/f'main/{s}.gz');z=state(r['root'])
        # One parent quote to seed the cache. Same child budget pooled across retries.
        parent=u.quote(z,4,5,2,2000000,True)
        follow=nextpos(z,parent['path'][0])
        row=dict(s=s,init=parent)
        for key in ('warm','cold'):
            left=100000;log=[]
            for t,cap in [(5,60000),(4,25000),(3,12000),(2,2997)]:
                assert cap<=left
                a=u.quote(follow,4,t,2,cap,key=='cold'and not log)
                left-=a['visits'];log.append(a)
                if a['path']:break
            row[key]=log
        print(s,[(k,row[k][-1]['t'],sum(a['visits']for a in row[k])) for k in ('warm','cold')])
        trials.append(row)
    u.close()
    # Same public R state, full support leaf G, same depth and cap, compact vs q1.
    g=pair.Candidate('q1');v=[]
    for s in (955071,954421,959483):
        r=read(Z3/f'main/{s}.gz');z=state(r['root'])
        q=g.quote(z,4,5,2,2000000,True)
        a=x.plan(z,4,5,r['hp'],2000000,2,True)
        assert abs(q['v']-a['v'])<1e-8 and same(z,q['path'])==same(z,[dp.ACT[k]for k in a['path']])
        v.append(dict(s=s,q1=q,x=a))
    g.close();x.close()
    put3('budget.gz',dict(parent=trials,architecture=v))
if __name__=='__main__':main()
