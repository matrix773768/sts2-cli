"""First proposals by disposition. Do not restrict to changes with a realized effect."""
from native import *
from scope import ticket
MODES=ARMS[2:]
def collect(label,group,n):
    g8=label=='final'
    assert g8 or label=='reject'
    pop=roster(group);sites={};counter=collections.Counter()
    for j,r in enumerate(pop[:n]):
        confirm(r,j,group)
        t=data(answer(group,j,'T'))['result']
        for m in MODES:
            y=data(answer(group,j,m))['result']
            for at,turn,_,_,h in y['log']:
                if 'resource'not in h:continue
                k=h['resource']
                if k['status']!=('changed'if g8 else 'test'):continue
                assert k['test']and t['tape'][:at]==y['tape'][:at]and point(t,at)==strip(h)
                word=h['options'][h['best']][0]
                other=h['options'][k['challenger']][0]
                assert word!=other and k['committed']==(other if g8 else word)
                assert t['tape'][at:at+len(word)]==word
                assert y['tape'][at:at+len(k['committed'])]==k['committed']
                key=r['id']+'-'+str(at)
                site=sites.setdefault(key,dict(name=key,j=j,r=r,at=at,prior=strip(h),prefix=t['tape'][:at],
                    paths=[word],methods={},turn=turn))
                assert site['paths'][0]==word and m not in site['methods']
                if other not in site['paths']:site['paths'].append(other)
                site['methods'][m]=site['paths'].index(other)
                counter[m]+=1
                break
    u=list(sites.values())
    if g8:
        assert bind(eq.cases,get=data)(MODES,pop[:n],lambda _,m,r:answer(group,pop.index(r),m))==[
            dict({k:v for k,v in s.items()if k!='turn'},meta={m:point(data(answer(group,s['j'],m))['result'],s['at'])['resource']
            for m in s['methods']})for s in u]
    return u
def register(group):
    check()
    live=group=='native';count=105 if live else 6
    if live:
        assert data('cohort.gz')['population']==roster(group)
        assert len(list((OUT/group).glob('*.gz')))==735
    known=set()
    for label in ('early','mid','deep'):
        m=data(f'recheck/{label}.gz')
        known.update(ticket(label,g,k)for g in m['cases']for k in range(m['n']))
    for label,n in [('final',96),('reject',24)]:
        u=collect(label,group,count)
        ids={ticket(label,g,k)for g in u for k in range(n)}
        assert len(ids)==len(u)*n and ids.isdisjoint(known)
        known.update(ids)
        w=sum(len(g['paths'])for g in u)
        print(group,label,len(u),w,w*n)
        if not live:continue
        ledger=hashlib.sha256()
        for j in range(count):
            for m in ARMS:ledger.update(bytes.fromhex(digest(OUT/answer(group,j,m))))
        p='recheck/'+label+'.gz'
        put(p,dict(utc=now(),label=label,tag='reval',exe=binary('reval'),cases=u,n=n,
            tickets=hashlib.sha256(orjson.dumps(sorted(ids))).hexdigest(),modes=MODES,source=ledger.hexdigest()))
        stamp('LOCK-'+label.upper(),dict(target='first '+label+' proposal by arm and episode, from same T prefix, commit one segment then frozen T',
            worlds=n,sites=len(u),alternatives=w-len(u),denominator=count,baseline='original T decision',source=ledger.hexdigest()),
            [DOC/'LOCK-NATIVE.json',DOC/'NATIVE.md',OUT/'cohort.gz',OUT/p,P/'recheck.py',SRC/'build/reval/pin.json'])
if __name__=='__main__':register(sys.argv[1])
