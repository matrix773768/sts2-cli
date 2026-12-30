"""Full probability ledger on selected physical paths. Matching a label is
never used to merge two positions. Recommendations are not rule bounds."""
from sumss import *
from backcheck import replay,choose,review,near
import types
def policy(tree,mode):
    actions={};quotes={}
    def observer(values):
        j=choose(values)
        i=len(tree)-1-len(actions)
        actions[i]=j;quotes[i]=values
        return j
    fn=types.FunctionType(replay.__code__,dict(replay.__globals__,choose=observer))
    groups=[]
    j,cost,stats,weights,count=fn(tree,mode,groups)
    assert len(actions)==len(tree)
    return actions,quotes,{(q['node'],q['at']):q for q in groups}
def follow(t,l,a,j,transfers):
    z=Counter()
    outputs=[]
    def path(i,which,p,depth,flags):
        y=t[i][4][which]
        spent,base,v,lo,hi,end,edges=y
        if not edges:
            z['term'if end else'leaf']+=p
            return
        tokens=l[i]['paths'][which][1]
        is_end=tokens[-1]=='EndTurn'
        trans=transfers.get((i,which))
        targets={g[0]:g for g in trans['receivers']}if trans else{}
        for w,real,c,b,k,*extra in edges:
            assert -1.e-9<=real<=w+1.e-9
            g=p*(w-real);amount=p*real
            z['gap']+=g
            if k in targets:
                r=targets[k]
                z['propPhysical']+=amount
                z['propProxy']+=g
                z['absImpact']+=(abs(r[4])*amount+abs(r[5])*g)*.001
                z['netImpact']+=(r[4]*amount+r[5]*g)*.001
                outputs.append(dict(node=i,action=which,link=k,p=amount,g=g,reach=p,move=r[4]*.001,
                    absolute=(abs(r[4])*amount+abs(r[5])*g)*.001))
            if k<0:
                z['term']+=amount
                continue
            assert k>i and l[k]['depth']==l[i]['depth']+1
            free=len(t[k][4])>1
            crossed=l[k]['turn']>l[0]['turn']
            if free and depth<3:z['D'+str(depth+1)]+=amount
            spans={'next':free and ('ended'in flags or is_end),
                 'turn':crossed,'twoTurns':l[k]['turn']>=l[0]['turn']+2,
                 'pile':l[k]['stock']>l[i]['stock']and l[k]['waste']<l[i]['waste'],
                 'damage':l[k]['hp']<l[i]['hp'],'ended':is_end}
            extra_flags=set()
            for field,ok in spans.items():
                if ok and field not in flags:
                    z[field]+=amount
                    extra_flags.add(field)
            if amount:path(k,a[k],amount,depth+int(free),flags|extra_flags)
    path(0,j,1.,0,set())
    near(z['term']+z['gap']+z['leaf'],1.,1e-7)
    assert z['D1']>=z['D2']-1e-8 and z['D2']>=z['D3']-1e-8
    return z,outputs
def record(y):
    tree=y['trace']['tree'];l=y['s']['details'];s=y['s']
    r=y['r'];key=r['key'];labels=ledger(y)
    assert [q[2]for q in l[0]['paths']]==menu(y)
    result=[]
    for m in (2,12,13,17):
        a,quote,g=policy(tree,m)
        z=labels[m]
        assert a[0]==z[1]
        for k,stage in [(1,'search'),(2,'commit')]:
            q=z[k]
            t,details=follow(tree,l,a,q,g)
            if stage=='search':
                for u,v in zip(['term','leaf','gap','next'],[0,1,2,7]):near(t[u],z[6][v],1e-7)
                if m!=2:near(t['propPhysical']+t['propProxy'],z[6][8],1e-7)
            keys='D1 D2 D3 next term leaf gap turn twoTurns ended pile damage propPhysical propProxy absImpact netImpact'
            result.append(dict(key=key,donor=r['donor'],cell=r['cell'],m=m,stage=stage,branch=q,**{k:t[k]for k in keys.split()}))
    return result
def check_all():
    from coldss import negatives
    from fixedss import sample
    counts=Counter();allrows=[];manifest={};tamper={}
    for i,r in enumerate(sample('held')):
        k=r['key'];path=OUT/'detail/hf'/(k+'.gz')
        x=read(path)
        manifest[k]=digest(path)
        assert x['r']==r
        cx=review(x)
        if not tamper and cx['checked_laws']:tamper=negatives({},x)
        counts.update(cx)
        allrows.extend(record(x))
        if i%100==99:info(i+1,counts['modes'])
    assert len(tamper)==3 and len(allrows)==8*519
    rows=[]
    for (mode,stage),x in groups(allrows,'m stage'):
        for cell in ('all','Boss','other'):
            v=[q for q in x if cell=='all'or q['cell'].endswith('Boss')==(cell=='Boss')]
            keys='D1 D2 D3 next term leaf gap turn twoTurns ended pile damage propPhysical propProxy absImpact netImpact'
            rows.append(dict(m=mode,stage=stage,group=cell,n=len(v),nextLess1=sum(t['next']<.01 for t in v),
               touched=sum(t['propPhysical']+t['propProxy']>1.e-8 for t in v),**brief(v,keys)))
    if not (OUT/'verify/backups.gz').exists():
        save('verify/backups.gz',orjson.dumps(dict(manifest=manifest,tests=tamper,counters=counts,data=allrows)))
    else:assert get('verify/backups.gz')==dict(manifest=manifest,tests=tamper,counters=counts,data=allrows)
    output('REACH',rows)
    info(counts,tamper)
    print([q for q in rows if q['m']==12 and q['group']=='all'])
if __name__=='__main__':check_all()
