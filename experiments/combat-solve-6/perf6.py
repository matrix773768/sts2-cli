from lock6 import *
def measure():
    locked()
    sub=cases()[:4];data=actual(sub);lab=Host()
    out=[]
    try:
        for run in range(3):
            for tag in (['b1','old']if run%2 else ['old','b1']):
                with worker(tag)as u:
                    for r in sub:
                        x=data[r['entry']];key=r['case']
                        ref=read(Z/'final/b1'/(key+'.gz'))['D']
                        g=BoundGame(x['f']);s=g.init
                        compare(g,s,u,x['f'])
                        act=ref['states'][0]['action']
                        micro=list(map(float,u.call(g,'bench',s,act,12000)))
                        q,_=u.plan(g,s,1)
                        assert q['path']==ref['quotes'][0]['path']
                        def quote():return u.plan(g,s,1)[0]['edges']
                        t=timed(u,quote,5)
                        z=record(lab,u,r,x,1,BoundGame)
                        for k in ('terminal','states','tape','full','loss','dead','switch'):assert z[k]==ref[k],k
                        assert [[v[k]for k in ('edges','truncated','hits','path','value')]for v in z['quotes']]==[[v[k]for k in ('edges','truncated','hits','path','value')]for v in ref['quotes']]
                        out.append(dict(case=key,tag=tag,run=run,micro=micro,quote=t,edges=q['edges'],cap=sum(v['truncated']for v in z['quotes']),**{k:z[k]for k in ('wall','cpu','physical')}))
                print(run,tag)
    finally:lab.close()
    save('perf.gz',out)
if __name__=='__main__':measure()
