"""Independent reference and scoring AFTER all composition answers have been committed."""
from tournament import setup
from numbers_io import independent,forms
from lab import *
from api import EMPTY,LOOK
from cpu import run
import weak_vm as route
from itertools import combinations
OUT=D/'compose'
def reference(world,params):
    s,e,t,alarm,rows=world
    a,b,c,r,g,d,f=params
    projections=[[independent(v,p,row)for row in rows]for v,p in s]
    x,y,z=[projections[k]if k!=-1 else [0]*len(rows)for k in (a,b,c)]
    scores=[(u,u+v,u-v,max(u-v,0),u,u if alarm else v)[r] for u,v in zip(x,y)]
    feasible=[]
    for n in range(1,len(rows)+1 if d else 2):
        for pack in combinations(range(len(rows)),n):
            if g&1 and sum(rows[j][16]for j in pack)>e:continue
            if g&2 and sum(z[j]for j in pack)<t:continue
            feasible.append((sum(scores[j]for j in pack),sum(y[j]for j in pack)))
    if not feasible:return EMPTY
    def view(values):return (max(values),min(values),sum(values),max(values)-min(values))[f]
    u,v=zip(*feasible)
    return view(u)-(view(v)if r==4 else 0)
def cases(lock):
    c,p,x,y=setup();alloc=js(OUT/'allocation.json');frames=unpack(OUT/'frames.gz')
    assert fh(OUT/'frames.gz')==lock['worlds'] and fh(OUT/'allocation.json')==lock['allocation']
    obs=unpack(OUT/'questions.gz');assert fh(OUT/'questions.gz')==lock['questions']
    lut=route.layout();base=route.weights(2)
    result=[];upper=[]
    for gid,group in enumerate(alloc):
        trees=[(forms(c[i][0])[c[i][2]],p[i])for i in group]
        def mapped(z,pos):return lut.index(next(pos))if z=='v'else [z[0],mapped(z[1],pos),mapped(z[2],pos)]
        m=dict(base,slots=base['slots']|{str(31+j):mapped(v,iter(positions))for j,(v,positions)in enumerate(trees)})
        forbidden={a.tobytes()for i in group for a in x[i].T}
        for w,qs in frames[gid]:
            for row in w[4]:
                h=np.array(row[:8],np.int32).tobytes()
                assert h not in forbidden
                forbidden.add(h)
            for name,q,signal,params in qs:
                assert [gid,name,q,signal]==obs[len(result)]
                world=w[:3]+[signal,w[4]]
                target=reference([trees]+world[1:],params)
                code=route.generate(m,q,lambda op:signal,lut)
                v=run(code,world)
                assert v[:2]==(target,0) and v.looked==(params[3]==5),(gid,q,params,v,target,code)
                upper.append(v)
                result.append((world,target))
    assert len(result)==len(obs)==21600
    return result,upper
def readout(cases0,key,codes):
    m=np.array([run(code,w)for code,(w,t)in zip(codes,cases0,strict=True)],np.int64)
    return save_np(OUT/'evaluated'/(key+'.npz'),meters=m),m
def score():
    cfg=js('composition-lock.json')
    delivery=js(OUT/'submitted.json')
    assert delivery['lock']==fh('composition-lock.json')
    assert all(fh(k)==v for k,v in cfg['source'].items())
    work,upper=cases(cfg)
    truth=np.array([t for w,t in work],np.int64)
    oracle=save_np(OUT/'upper.npz',meters=np.array(upper,np.int64),target=truth)
    assert len(delivery['receipts'])==36
    results={};allhit={};records=[];paired=[]
    for r in delivery['receipts']:
        key='{mode}-{rule}-{n}'.format(**r)
        path=OUT/'actions'/(key+'.gz')
        assert fh(path)==r['actions']
        h,m=readout(work,key,unpack(path)['codes'])
        assert key not in results
        results[key]=h
        correct=(m[:,0]==truth)&(m[:,1]==0)
        allhit[key]=correct.reshape(240,18,5)
        for section,cols in [('single',[0]),('double',[1]),('together',[2]),('switch',[3,4]),('three',[2,3,4]),('all',list(range(5)))]:
            keep=np.isin(np.arange(len(work))%5,cols)
            v=m[keep];ok=correct[keep];empty=truth[keep]==EMPTY
            records.append(dict(method=key,section=section,n=len(v),correct=ok.sum(),invalid=(v[:,1]!=0).sum(),empty=empty.sum(),empty_ok=(ok&empty).sum(),all_ok=ok.reshape(240,-1).all(1).sum(),groups=240,steps=v[:,2].sum(),reads=v[:,3].sum(),cells=v[:,4].sum(),work=v[:,5].sum(),max_steps=v[:,2].max(),max_reads=v[:,3].max(),max_work=v[:,5].max()))
        if r['n']==16:print(key,records[-2]['all_ok'],records[-2]['correct'],records[-1]['all_ok'],flush=True)
        safety()
        if left()<7000 or (X/'PAUSE').exists():raise InterruptedError()
    rng=np.random.default_rng(20261222)
    for n in cfg['doses']:
        for key2 in [f'mixed-short-{n}',f'minimum-short-{n}']:
            key=f'longer-short-{n}'
            u=allhit[key][:,:,2:];v=allhit[key2][:,:,2:]
            for kind in ['strict','individual']:
                lhs,rhs=[op.reshape(240,-1).all(1).astype(float) if kind=='strict' else op.reshape(240,-1).mean(1)for op in (u,v)]
                delta=lhs-rhs
                lo,hi=np.quantile(delta[rng.integers(240,size=(5000,240))].mean(1),[.025,.975])
                paired.append(dict(first=key,second=key2,metric=kind,benefit=(delta>0).sum(),loss=(delta<0).sum(),ties=(delta==0).sum(),n=240,estimate=delta.mean(),lo=lo,hi=hi))
    h=table('composition-results',records)
    z=table('composition-contrasts',paired)
    print(put('composition-account.json',dict(lock=fh('composition-lock.json'),submitted=fh(OUT/'submitted.json'),oracle=oracle,rows=len(work),scores=results,report=h,contrasts=z)))
if __name__=='__main__':
    with job('compose-grade'):score()
