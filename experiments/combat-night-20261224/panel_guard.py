"""Validate cache provenance and dry-run a prospective panel before committing resources.
No battle, new run, rollout, data write or power change. Working paths are restricted
to existing immutable campaign ledgers and the designated extension directory.
"""
from nbase import *
import re
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import nightfixed as n
from types import SimpleNamespace
OUT=HOME/'extensions'
def checked(p):
    assert p.absolute()==p.resolve(),p
    assert p.is_file() and not p.lstat().st_file_attributes&1024,p
    return p
def validate_blob(item):
    path,digest=item
    assert fh(checked(path))==digest,path
    return path.stat().st_size
def check_name(label):
    assert re.fullmatch(r'[A-Za-z0-9]{1,32}',label) and not Path(label).is_reserved(),label
    assert label.lower()not in {'failures','meter','power'},label
    return label
def locate(label):
    label=check_name(label)
    paths=[p/label for p in (OUT,n.BP) if (p/label).is_dir()]
    assert len(paths)==1,label
    d,=paths
    assert d.resolve()==d and not d.lstat().st_file_attributes&1024
    return d
def isolate(supervisor):
    # Keep the original supervisor executable unchanged. Its exception handler
    # uses this output root after opening and acquiring the shared lock.
    assert Path(supervisor.__file__).resolve()==H/'nightjob.py'
    assert supervisor.HOME==HOME and OUT.resolve()==OUT
    supervisor.HOME=OUT
def audit(request,user):
    check_name(request.build);check_name(request.tag)
    assert OUT.resolve()==OUT and not (n.BP/request.tag).exists()
    tags=[] if request.cache=='-' else request.cache.split(',')
    assert len(tags)==len({k.casefold() for k in tags}) and request.tag.casefold()not in {k.casefold() for k in tags}
    for s in tags:locate(s)
    cfg=n.runtime(request.build)
    seals={}
    if (T/'closed.json').exists():
        closed=read(T/'closed.json')
        assert closed['artifacts']==fh(checked(HOME/'assets.json.gz'))
        seals={q:h for q,b,h in read(HOME/'assets.json.gz') if q.endswith('/verified.json')}
    def sealed(d):
        f=checked(d/'verified.json')
        key=f.relative_to(HOME).as_posix()
        if seals and (n.BP in f.parents or key in seals):assert fh(f)==seals[key],f
        return read(f)
    for label in tags:sealed(locate(label))
    base=request.arms.split(',')
    arms={x:n.policy(x)|dict(nshare=True) for x in base}
    assert len({k.casefold()for k in list(arms)+list(user)})==len(base)+len(user)
    for label,q in user.items():
        assert q['cap']in range(8,3073)
        arms[label]=dict(q,nshare=True)
    identities={x:n.ident(cfg,v)for x,v in arms.items()}
    assert len(set(identities.values()))==len(arms)
    pool,rows=n.xp.roster('b2',request.size)
    binder=read(T/'pool/b2/verified.json')
    assert binder['sha']==fh(T/'pool/b2/done.json') and binder['count']['indexed']==32768
    index=n.indexes(OUT,tags)
    jobs,hit,bill=n.partition(pool,rows,identities,index)
    assert len(hit)+sum(bill.values())==request.size*len(arms)
    receipts={};sources=Counter()
    @lru_cache(None)
    def ledger(name):
        base=locate(name)
        verified=sealed(base)
        assert verified['grade']=='FULL' and verified['done']==fh(checked(base/'done.gz'))
        return base,n.provenance(base)
    for key,z in hit.items():
        name=z['origin_run'];m=z['master']
        assert m.isdecimal() and len(m)<=21 and z['full']and key==z['key']
        d,(meta,spec)=ledger(name)
        assert z['contract']in spec['contracts'].values() and z['file']==meta['groups'][m]
        file=n.group_path(d,m)
        assert receipts.setdefault(file,z['file'])==z['file']
        sources[name]+=1
    with ThreadPoolExecutor(max_workers=3)as workers:
        amount=sum(workers.map(validate_blob,receipts.items()))
    result=dict(build=request.build,positions=request.size,arms=list(arms),tasks=len(rows)*len(arms),
        keys=len(hit),provenance=dict(sources),remaining=dict(bill),donors_to_issue=len(jobs),
        files=len(receipts),logical_hashed=amount,inputs=sig(rows),plan=sig(jobs),runtime=sig(cfg),
        policy='all hit groups present by origin digest, no additional battles in preview')
    return result
def proof():
    # Immutable positive test and isolated negatives, no injection into any actual manifest.
    owner=SimpleNamespace(HOME=HOME,__file__=H/'nightjob.py')
    isolate(owner)
    assert owner.HOME==OUT and HOME!=owner.HOME
    source=H/'panel_guard.py'
    assert validate_blob((source,fh(source)))==source.stat().st_size
    checks=[]
    def reject(name,f):
        try:f()
        except (AssertionError,FileNotFoundError,ValueError):checks.append(name);return
        raise AssertionError(name)
    reject('wrong supervisor',lambda:isolate(SimpleNamespace(__file__=source,HOME=HOME)))
    reject('edited',lambda:validate_blob((source,'unrelated')))
    reject('missing',lambda:validate_blob((H/'absent-receipt.gz','unrelated')))
    reject('directory',lambda:validate_blob((H,'unrelated')))
    for label in ('..','F/5','a:b','NUL','meter','failures'):
        reject(label,lambda:check_name(label))
    reject('same-arm',lambda:audit(SimpleNamespace(build='n12',tag='auditNight',cache='-',size=128,arms='P,P192'),{}))
    print('no write, rejected',checks)
if __name__=='__main__':proof()
