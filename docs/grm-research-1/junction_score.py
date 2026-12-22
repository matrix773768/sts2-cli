"""Fresh micro-engine traces only after locking all predictions. Both pressures use the identical truth."""
from junction_blind import *
FIELDS=['entire','value','hand','low','high','both','regret','full','selected_same','best_changes','pressure_reacts']
def check():
    u=js('junction-lock.json')
    assert u['parent']==fh('junction-support.json')
    assert all(fh(k)==v for k,v in u['file'].items())
    assert all(fh(J/k)==v for k,v in u['inputs'].items())
    assert fh(J/'public.gz')==u['public']
    q=unpack(J/'public.gz')
    assert q==cases()
    assert len(q)==u['n']==len(u['parts'])
    return u,q
def produce():
    u,q=check()
    for i,h in enumerate(u['parts']):assert h==fh(J/'prediction'/('%04d.gz'%i))
    raw0=e.dual('junction/hold',[c for t in q for c in t['commands']],mode='tree')
    expected=[]
    for idx,z in enumerate(raw0):
        t=q[idx//3]
        world={str(v[0]).lstrip('0'):read(v)for v in z}
        assert len(world)==len(z)
        assert list(world[''])==t['x'][:8]+[70]
        expected.append(world)
    print(len(expected),sum(len(k)for k in expected),put(J/'reference.gz',expected))
def compare(item,truth,t):
    pred,output=item
    h=t['x'][1]
    outcomes=[];losses=[];choice=[];values=[];optimal=[];plans=[];valid=[]
    for p,(arm,paths,means)in zip(t['ps'],output):
        assert decision(pred,h,p)==(arm,paths,means)
        accepted=[max(reward(v,h,p)for v in route.values())for route in truth]
        optimum=max(accepted)
        optimal.append(accepted.index(optimum))
        path=paths[arm];target=truth[arm];k=path
        while k not in target:k=k[:-1]
        real=target[k]
        ok=path==k or real[1]==0
        loss=optimum-reward(real,h,p)
        assert loss>=0
        outcomes.append(int(ok and not loss))
        losses.append(loss)
        valid.append(ok)
        plans.append((arm,path))
        choice.append(accepted[arm]==optimum)
        values.append(accepted==means)
    return [int(pred==truth),int(all(values)),int(all(choice)),*outcomes,int(all(outcomes)),sum(losses),int(all(valid)),int(plans[0][0]==plans[1][0]),int(optimal[0]!=optimal[1]),int(plans[0]!=plans[1])]
def score():
    u,q=check()
    by=[];ref=unpack(J/'reference.gz')
    for i,t in enumerate(q):
        f=J/'prediction'/('%04d.gz'%i)
        assert fh(f)==u['parts'][i]
        y=unpack(f)
        v=[compare(r,ref[3*i:3*i+3],t)for r in y['unique']]
        by.append([v[j]for j in y['ids']])
    vals=np.asarray(by,dtype=np.int32)
    assert vals.shape==(len(q),513,len(FIELDS))
    print('sealed',save_np(J/'scored.npz',scores=vals,fields=np.array(FIELDS)))
    assert vals[:,:,-4].min()==1
    groups=[(k,np.arange(len(q))[np.array([v['group']==k for v in q])])for k in GROUPS]+[('all',np.arange(len(q)))]
    source=js(J/'fits.json')['rows']
    outputs=[];details=[];store=defaultdict(list)
    for k,w in source.items():
        mode='active'if int(k)==0 else 'uniform'
        for n in LEVEL:
            ties=w['eligible'][str(n)]
            for tie,which in [('first',ties[:1]),('mean',ties)]:
                z=vals[:,which].mean(1)
                store[(mode,tie,n)].append(z)
                details.append(dict(policy=mode,ties=tie,dose=n,seed=k,count=len(which),roots=len(q),**dict(zip(FIELDS,z.sum(0)))))
    for k,trial in store.items():
        mode,tie,n=k
        val=np.mean(trial,0)
        for name,r in groups:
            outputs.append(dict(policy=mode,ties=tie,dose=n,group=name,roots=len(r),**dict(zip(FIELDS,val[r].sum(0)))))
    table('junction-doses',outputs);table('junction-draws',details)
    pairs=[];drop=[]
    for tie in ('first','mean'):
        for n in LEVEL:
            a=store['active',tie,n][0];b=np.mean(store['uniform',tie,n],0)
            for j in (0,1,2,5,6):
                d=(a-b)[:,j]
                rng=np.random.default_rng(203778)
                e0=np.zeros(5000)
                for name,u in groups[:-1]:
                    e0+=rng.choice(d[u],(len(e0),len(u))).mean(1)/len(GROUPS)
                    drop.append(dict(tie=tie,dose=n,stat=FIELDS[j],except_for=name,delta=np.delete(d,u).mean()))
                v=np.array([(a[:,j]-k[:,j]).mean()for k in store['uniform',tie,n]])
                pairs.append(dict(tie=tie,dose=n,stat=FIELDS[j],active=a[:,j].mean(),random=b[:,j].mean(),delta=d.mean(),low=np.percentile(e0,2.5),high=np.percentile(e0,97.5),more=(d>1.e-9).sum(),less=(d< -1.e-9).sum(),seed_min=min(v),seed_max=max(v)))
    table('junction-paired',pairs);table('junction-omit',drop)
    selected=[]
    for h in (0,36,37,512):
        for name,r in groups:selected.append(dict(model=h,group=name,count=len(r),**dict(zip(FIELDS,vals[r,h].sum(0)))))
        print(selected[-1])
    table('junction-special',selected)
    print(next(r for r in pairs if r['tie']=='mean'and r['stat']=='both'and r['dose']==4))
if __name__=='__main__':
    for cmd in sys.argv[1:]:
        with job('junction-'+cmd):dict(truth=produce,score=score)[cmd]()
