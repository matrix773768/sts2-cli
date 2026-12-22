"""Read two native snapshots per command. Score only after all predictions are locked."""
from lab import *
import tabletop as env
from latent_rules import F
def opened():
    lock=js('latent-lock.json')
    assert all(fh(p)==v for p,v in lock['source'].items())
    assert all(fh(F/p)==v for p,v in lock['inputs'].items())
    assert all(fh(F/'forecasts'/(k+'.gz'))==v for k,v in lock['methods'].items())
    assert fh(F/'public.gz')==lock['public']
    return lock,unpack(F/'public.gz')
def collect():
    lock,cases=opened()
    traces=env.dual('latent/truth',[c for r in cases for c in r['commands']],'tree')
    refs=[]
    for i,c in enumerate(cases):
        trees=[]
        for k in range(2):
            forest={};rows=traces[2*i+k]
            for r in rows:
                key=str(r[0])if r[0]else ''
                u=c['x'][1]-r[4]-2*max(c['pressure']-r[2],0)*int(not r[19])
                forest[key]=[u,env.readings(r)[:6]]
            trees.append(forest)
        refs.append(trees)
    print(put(F/'reference.gz',refs))
def comparison(arm,t,obs,guess):
    (take,policy,values),forecast=guess
    allv=[max(v[0]for v in tree.values())for tree in obs]
    assert values[take]==max(values)
    label=policy[take]
    issued=label
    while issued not in obs[take]:issued=issued[:-1]
    payoff,end=obs[take][issued]
    legal=label==issued or end[1]==0
    actual=payoff if legal else None
    elig='4'in obs[1]or any('4'in s for s in obs[1])
    count=sum(len(a)for a in obs)
    same=sum(1 for a,b in zip(obs,forecast)for k,u in a.items()if u==b.get(k))
    key=[a for a in obs[1]if a.startswith('4')and len(a)>=2]
    cfmax=max(allv)
    before=max(values)-values[0]
    truth=cfmax-allv[0]
    # Terminal technical holes stay separate; never award a correct rule for no activation.
    return dict(arm=arm,section=t['section'],entity=t['name'].rstrip('+'),form=t['name'],root=t['j'],known=int(elig),entire=int(obs==forecast),exact=int(values==allv),choice=int(allv[take]==cfmax),actual=int(actual==cfmax),extra=int(truth>0),gain_ok=int(truth==before),regret=cfmax-payoff,invalid=int(not legal),u0=allv[0],u1=allv[1],selected=take,plan='s'+label,oracle=cfmax,value=actual,states=count,ok_states=same,after=len(key),ok_after=sum(forecast[1].get(k)==obs[1][k]for k in key))
def score():
    lock,cases=opened()
    refs=unpack(F/'reference.gz')
    rows=[];totals=[];by=[]
    for name in lock['methods']:
        poses=unpack(F/'forecasts'/(name+'.gz'))
        rs=[comparison(name,*x)for x in zip(cases,refs,poses)]
        assert len(rs)==len(cases)
        rows+=rs
        for section in ('main','stress'):
            all0=[r for r in rs if r['section']==section]
            usable=[r for r in all0 if r['known']]
            fields='entire exact choice actual extra gain_ok regret invalid states ok_states after ok_after'.split()
            u=dict(arm=name,section=section,assigned=len(all0),n=len(usable),unknown=len(all0)-len(usable),**{k:sum(r[k]for r in usable)for k in fields})
            totals.append(u)
            if section=='main':print(name,*[u[k]for k in ['n','entire','exact','choice','actual','regret','invalid']])
            for key in sorted(set(r['entity']for r in all0)):
                sub=[r for r in usable if r['entity']==key]
                by.append(dict(arm=name,section=section,entity=key,assigned=sum(r['entity']==key for r in all0),n=len(sub),**{k:sum(r[k]for r in sub)for k in fields}))
    table('latent-deployment',totals);table('latent-entity',by)
    put(F/'decisions.gz',rows)
    a,b=([r for r in rows if r['arm']==tag and r['section']=='main'and r['known']]for tag in lock['primary'])
    assert [(r['form'],r['root'])for r in a]==[(r['form'],r['root'])for r in b]
    result=[]
    for key in ('entire','choice','actual','gain_ok','regret'):
        diff=np.array([s[key]-t[key]for s,t in zip(a,b)])
        x=np.array([r['entity']for r in a])
        result.append(dict(metric=key,n=len(x),gain=sum(diff>0),loss=sum(diff<0),delta=diff.mean(),effect=sum(diff[x==k].sum()>0 for k in set(x)),entities=len(set(x)),worst_leave_entity=min(diff[x!=k].mean() for k in set(x)),best_leave_entity=max(diff[x!=k].mean()for k in set(x))))
    table('latent-paired',result)
if __name__=='__main__':
    if sys.argv[1]=='get':
        with job('latent-collect'):collect()
    if sys.argv[1]=='score':
        with job('latent-score'):score()
