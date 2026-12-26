"""Fresh parent executable, controller-independent raw reader. No trial or planner import."""
from opt import *
sys.path.append(str(R/'experiments/outer-replay-0'))
from rp_worlds import identity
def timeline(r):
    before=r['before'];after=r['after'];x=[j-i for i,j in zip(before,after,strict=True)]
    assert min(x)>=0 and r['wall']==x[0]and 0<r['first']<=x[0]
    if r['arm']=='X':
        assert r['env']==x[3]and r['env_wall']is None
        cpu=x[1]+x[2]
    else:
        assert x[3]==x[2]==0 and r['env_wall']>=0 and 0<=r['env']<=x[1]
        cpu=x[1]-r['env']
    assert cpu==r['cpu']and cpu>=0 and max(r['peak'])<4e9
    return cpu
def commitment(a,history,rec):
    if rec['fallback']:
        assert len(rec['parts'])==1 and not rec['parts'][0]['t'] and rec['parts'][0]['bill']
        return
    old=0;work=0
    for (step0,state,seq,cost),p in zip(history,rec['parts'],strict=True):
        assert raw(state)==raw(p['root']) and p['at']==step0 and tuple(p['path'])==seq and p['paid']==cost
        amt,targets,den,size=boundary(a,*state,seq)
        assert den==p['den']and cost==amt and size==len(seq)
        if 'branch'in p:
            v=targets[p['branch']]
            assert v[-1]==p['weight']and p['weight']>0
        prev=p['previous'];assert bool(prev)==bool(old)
        if old:
            assert old==prev['t']and prev['path']
            assert boundary(a,*state,prev['path'])[-1]==len(prev['path'])
            work+=prev['visits']
        actual=prev
        for t in p['tries']:
            assert t['work']>0 and 0<t['visits']<=t['work']+1
            work+=t['visits']
            if t['path']:actual=t
        assert actual['path']==p['path']and actual['v']==p['value'] and p['t']==actual['t']>0
        assert p['status']==('new'if not prev else 'keep'if actual is prev else 'same'if prev['path']==p['path']else 'change')
        old=p['t']-int(seq[-1]=='E')
    assert work==rec['work']
def verify(lab,r,i,a,s,k):
    cpu=timeline(r)
    seed0=s*2048+32*a+i
    assert (r['arm'],r['n'],r['i'],r['a'])==(k,seed0,i,a)
    tape=r['tape']
    v=lab(seed=seed0,init=True,actions=tape)
    assert len(v)==len(tape)+1 and sha(raw(v[0]))==r['init']and sha(raw(v))==r['digest']
    assert 'board'not in v[-1]and all(0<=idx<len(f['menu'])and z['index']==idx for idx,f,z in zip(tape,v[:-1],v[1:],strict=True))
    charges=[q['paid']for q in v[1:]];assert charges==r['paid']
    loss=sum(max(0,p-t)for u in charges for p,t in u)
    death=int(loss==64)
    assert loss==r['loss']and 0<=loss<=64 and v[-1]['settled']==(0 if death else 70-loss)
    c=Counter();g,l,h=replay(seed0,v,c)
    assert r['c']==c and death==c['death']and 1-death==c['win']and sha(raw(h))==r['history']and rid(g)==r['root']
    rec=r['record']
    if k=='X':commitment(a,h,rec)
    else:
        assert rec['cap']==(192 if k=='P'else 2816)and rec['steps']==len(tape)
        assert rec['end']==[[not death,v[-1]['settled']]]and rec['status']==('Death'if death else 'BattleVictory')
        assert all(0<=q['step']<len(tape) for q in rec['log'])
    return [loss,death,cpu,g[1],g[2],len(h),len(tape)]
def audit(index,lab,data,plan,token):
    p=J/f'blind/{index:04}.gz';assert hashfile(p)==data[p.name]
    z=read(p);assert z['index']==index and z['lock']==token and z['mode']=='blind'
    output=[]
    for item,r in zip(z['entries'],plan,strict=True):
        logs=item['logs'];u=item['u']
        assert {k:str(v)for k,v in u.items()}==r and set(logs)==set('PWX')
        i,h1,h2,s,a=(int(r[k])for k in ['i','hp0','hp1','master','a'])
        assert len({x['init']for x in logs.values()})==1
        times=[logs[k]for k in u['order']]
        assert all(x['after'][0]<=y['before'][0]for x,y in zip(times,times[1:]))
        results=[]
        for k in 'PWX':
            row=verify(lab,logs[k],i,a,s,k)
            assert row[3:5]==[h1,h2]
            results.append(row)
        fallback=int(logs['X']['record']['fallback'])
        if fallback:assert logs['P']['digest']==logs['X']['digest']
        output.append([i,h1,h2,s,a,results,fallback])
    return output
def worker(n,j):
    data=read(J/'blind.json')['files'];token=hashfile(J/'confirm.json');lab=Lab()
    plan=list(spec.read(DOC/'PLAN.csv'))
    for i in range(j,len(data),n):
        dst=J/f'checked/{i:04}.gz'
        if not dst.exists():store(dst,audit(i,lab,data,plan[7*i:7*i+7],token))
    lab.close()
def review(n):
    t=time.monotonic();m=read(J/'confirm.json')['confirm']
    assert hashfile(J/'registry/confirmation.gz')==m['private_identity_manifest_sha256']
    data=read(J/'registry/confirmation.gz')['clusters']
    guardset=set(read(J/'exclude.gz'))
    ids=set()
    for r in data:
        v=identity(r['master'])
        assert v==r['private']and v['seed']not in guardset and v['low32']not in guardset
        assert v['low32']not in ids
        ids.add(v['low32'])
    assert len(data)==len(ids)==4*spec.TIERS[m['tier']]
    ps=[subprocess.Popen([sys.executable,'-B',__file__,str(n),str(j)])for j in range(n)]
    assert not any([p.wait()for p in ps])
    index=source(J/'checked')
    assert len(index)==len(data)
    store('native-review.json',dict(files=index,at=now(),seconds=time.monotonic()-t))
    print('checked',len(index),now(),time.monotonic()-t)
if __name__=='__main__':
    if len(sys.argv)==2:review(int(sys.argv[1]))
    else:worker(*map(int,sys.argv[1:]))
