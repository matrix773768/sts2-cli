"""Execution-order invariance audit. Use actual native steps and full boards.
Only the virtual child loop changes order. Restore ordering before any score,
priority, shared lookup, random allocation, tie break or real commitment."""
from hub7 import *
import archive7 as store
import truth7,replay7
import balance7
from f7_projector import version,launch
ORIGINAL=balance7.Pack.more
UPDATE=balance7.Pack.update
meter=Counter()
def transpose(job):
    return dict(job,keys=job['keys'][::-1],indices=job['indices'][::-1])
def ask(self,*a,**kw):
    d=ORIGINAL(self,*a,**kw)
    assert d['request']is self.job and self.job['full']and not self.job.get('pack7')
    return {'request':transpose(self.job)}
def collect(self,msg):
    assert 'table7'not in msg
    block=msg['columns']
    assert len(block)==len(self.job['keys'])
    assert all(len(line)==len(self.job['indices'])for line in block)
    meter.update(batches=1,worlds=len(block),trials=sum(map(len,block)),
        steps=sum(p['n']for line in block for p in line),
        expanded=sum('bound'in p for line in block for p in line))
    msg['columns']=[v[::-1]for v in block[::-1]]
    return UPDATE(self,msg)
def trial(name,arms,n='0'):
    assert g and g.startswith('order7')and name.isidentifier()
    assert not(W/name).exists()
    policy=checkpins('FROZEN')
    roster=panel('locked')
    if int(n):roster=roster[:int(n)]
    if not W.exists():replay7.prepare()
    modes=arms.split(',')
    opts={}
    for m in modes:
        a=version(m)
        assert a==policy['versions'][m]and a['compact']
        opts[m]=dict(a,compact=False,full=True)
    balance7.Pack.more=ask;balance7.Pack.update=collect
    first=pulse('checkOrder',True)
    capped=False
    with closing(launch('replay'))as v:
        actual=[]
        for i,(r,b)in enumerate(roster):
            if state()['left']<1050:capped=True;break
            for k in modes[::-1]:
                x=v.run(b,opts[k])
                log(W/name/k/(r['id']+'.gz'),dict(b=b,case=r,mode=k,cfg=v.opts,result=x,offline=None))
            actual.append(r['id'])
            pulse('mirror')
            if not i%30:print(i,meter['trials'],round(state()['elapsed']-first['elapsed'],3),flush=True)
        log(H/(name+'.json'),dict(first=first,last=pulse('finishMirror'),cases=actual,capped=capped,arms=modes,
            code=digest(X/'reverse7.py'),counts=meter,identity=v.identity()))
    print(name,len(actual),meter,flush=True)
def crop(record,audit):
    counts=Counter()
    if audit:
        assert record['cfg'].pop('full')and not record['cfg']['compact']
        record['cfg']['compact']=True
    def split(job):
        assert job['full']==audit
        job['full']=False
        assert job.pop('pack7',False)==bool(job['depth']and not audit)
    for logrow in record['result']['world']['search_log']:
        f=logrow['f6'];o=f.get('offer',{});z=f.get('result7',{})
        if 'request'in o:
            j=o['request']
            assert j==(transpose(z['steps'][0]['job'])if audit else z['steps'][0]['job'])
            if audit:o['request']=j=transpose(j)
            split(j)
        for step in z.get('steps',[]):
            job=step['job']
            split(job)
            if job['depth']and not audit:
                total,n=step.pop('transport')
                assert total==step['cCount']and total>=n
            else:assert 'transport'not in step
            counts.update(batches=1,worlds=len(job['keys']),trials=len(job['indices'])*len(job['keys']),
                 steps=step['n'],expanded=step['cCount'])
    return counts,truth7.semantic(record)
def check(tag,name):
    assert not g and tag.startswith('order7')and tag.isidentifier()and name.isidentifier()
    base=H.parent/tag;folder=W.parent/(W.name+'-'+tag)
    memo=get(base/(name+'.json'))
    sha=digest(X/'reverse7.py')
    assert memo['code']==sha and not memo['identity']['denied']
    binary=digest(H/'clean/cold7/f5.exe')
    assert memo['identity']['binary']['sha256']==binary
    sums=defaultdict(Counter);pairs=hashlib.sha256()
    for i,k in enumerate(memo['cases']):
        for m in memo['arms']:
            f=k+'.gz'
            a,x=crop(get(folder/name/m/f),True)
            b,y=crop(get(W/'cold'/m/f),False)
            assert a==b and x==y,(k,m,compare.delta(x,y))
            pairs.update(bytes.fromhex(sig(x)))
            sums[m].update(a)
        if not i%60:print(k,i,flush=True)
    assert sum(sums.values(),Counter())==memo['counts']
    summary=dict(sha=sha,name=name,entries=len(memo['cases']),counts=sums,tally=memo['counts'],
        elapsed=memo['last']['elapsed']-memo['first']['elapsed'],capped=memo['capped'],digest=pairs.hexdigest())
    store.record(base/('check'+name+'.json'),summary)
    print('exact',summary['entries'],summary['tally'],summary['elapsed'])
def closeout(tag,*names):
    assert not g and tag.startswith('order7')and tag.isidentifier()
    base=H.parent/tag;folder=W.parent/(W.name+'-'+tag)
    docs=[get(base/('check'+name+'.json'))for name in names]
    assert all(d['sha']==digest(X/'reverse7.py')for d in docs)
    sources=[X/'reverse7.py']
    for root in [base,folder]:
        items=store.contents(root)
        store.put(root/'evidence.sha256',store.hashblock(root,[p for p,n in items]))
        store.record(root/'closed.json',dict(entries=sum(r['entries']for r in docs),bytes=sum(n for p,n in items),
                files=len(items),marker=digest(root/'evidence.sha256')))
        sources.extend(root/a for a in ('closed.json','evidence.sha256'))
    store.record(D/'ORDER.json',dict(tag=tag,role='post-seal parity only',studies=docs,
        files={p.relative_to(R.parent).as_posix():digest(p)for p in sources}))
if __name__=='__main__':dict(run=trial,check=check,seal=closeout)[sys.argv[1]](*sys.argv[2:])
