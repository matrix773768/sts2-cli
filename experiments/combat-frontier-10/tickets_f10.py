"""Make matched native outcomes from commitments. No feature or actor code for the new networks."""
from bridge_f10 import *
from teacher8 import teacher,continuation,paired
PARTS=['demo','train','dev','noise','fixed','switch','plan','diagnose']
def key(stage,index,u):
    assert 0<=index<100000 and 0<=u<64
    return 850000000000000+PARTS.index(stage)*1000000000000+index*800003+u*7877
def score(x,frames,j):
    assert frames[-1]['settled']==x['settled']
    assert [f['index']for f in frames[1:]]==x['tape']
    paid=sum(max(0,a-b)for f in frames[j+1:]for a,b in f['paid'])
    actions=[f['detail'][i]for f,i in zip(frames[j:],x['tape'][j:])]
    return dict(hp=x['settled'],won=int(x['settled']>0),paid=paid,drinks=sum(a.startswith('DrinkPotion')for a in actions),
        steps=len(actions),turns=len(set(f['board']['turn']for f in frames[j:]if 'board'in f)),
        proof=sig([frames[-1],actions]),board=sig(frames[j]['board']))
def tasks(stage):
    if stage=='demo':return get(W/'demo.json')['tasks']
    p=W/'jobs'/(stage+'.gz')
    assert digest(p)==get(D/(stage.upper()+'JOB.json'))['plan']['sha']
    return get(p)
def run(stage,part='0',parts='1'):
    tag=stage+'label'+part
    t=tick(tag,True);inputs=tasks(stage);idx=book();ref={};count=Counter()
    pending=[(i,r)for i,r in enumerate(inputs) if i%int(parts)==int(part)and not(W/'labels'/stage/(r['root']+'.gz')).exists()]
    for _,r in pending:
        k=r['case']
        if k not in ref:ref[k]=prefix(idx[k])
    with ExitStack()as ctx:
        if stage=='plan':e=ctx.enter_context(closing(n.start()))
        else:e=ctx.enter_context(closing(teacher()))
        obs=ctx.enter_context(closing(h.port.Paired()))
        start=time.perf_counter()
        for num,(i,r)in enumerate(pending):
            guard(False)
            b=ref[r['case']];j=r['step'];assert j==len(r['prefix'])
            records=[];ts=time.perf_counter()
            for u in range(r['columns']):
                seed=key(stage,i,u)
                for a in r['indices'][::1-2*(u%2)]:
                    seq=r['prefix']+r['words'][a]
                    s=time.perf_counter()
                    if stage=='plan':
                        y=e.run(b,v.j.cfg('Plan'),dict(audit_force=seq,resalt_at=j,resalt_key=seed))['world']
                        x=dict(tape=y['tape'],settled=y['settled'][0]['hp'])
                        assert x['tape'][:len(seq)]==seq
                    else:x=continuation(e,b,seq,j,seed)
                    elapsed=time.perf_counter()-s;z=time.perf_counter()
                    f=paired(obs,b,x['tape'],j,seed)
                    record=score(x,f,j)
                    assert record['board']==r['base'],(i,r['root'],record['board'],r['base'])
                    records.append(dict(a=a,u=u,key=seed,tape=x['tape'][j:],s=elapsed,replay=time.perf_counter()-z,**record))
                    count['tickets']+=1
            log(W/'labels'/stage/(r['root']+'.gz'),dict(index=i,request=sig(r),times=time.perf_counter()-ts,records=records))
            if num%8==0 or stage=='demo':
                tick(tag);print(stage,part,num+1,len(pending),count['tickets'],round(time.perf_counter()-start,2),flush=True)
    log(H/(tag+'_'+str(time.time_ns())+'.json'),dict(start=t,end=tick(tag),count=count,roots=len(pending)))
if __name__=='__main__':run(*sys.argv[1:])
