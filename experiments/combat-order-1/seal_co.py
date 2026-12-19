"""Seal the effective trajectories and all evidence, including superseded and failed attempts."""
from co import *
from rp_stats_co import csvout
import rp_seal12
DOC=REPO/'docs/combat-order-1-results.md'
EXCLUDED=('closed.json','inventory.json.gz')
def source():
    for row in (D1/'SHA256SUMS').read_text('utf8').splitlines():
        h,name=row.split('  ')
        assert sha(D1/name)==h
    code=[p for p in D1.iterdir() if p.is_file()]
    def digest(p):
        if p in (DOC,) or p.name in ('README.md','.gitattributes'):
            return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        return sha(p)
    originals={'outer-research-review.md':'e812ea475991240910deccaac1636656aff481e61700f293c68696a35551c327',
               'deep-search.md':'7fc9b4c8fcfd4d55acfda7bb019d22377cc1b8e8c25b98bdff1d33d1ebd5b4f5'}
    extra=[REPO/'docs'/k for k in originals]
    for p in extra:assert sha(p)==originals[p.name]
    return {p.relative_to(REPO).as_posix():digest(p) for p in [DOC,REPO/'docs/combat-order-design.md',*extra,*code]}
def collect():
    rp_seal12.JOB=Z;rp_seal12.START=BEGIN
    jobs=rp_seal12.jobs()
    assert len(jobs)==len(list((Z/'tasks').iterdir())) and all(t['free_min']>90000000000 for t in jobs)
    assert {t['module'] for t in jobs if t['exit']==0}>={p.stem for p in D1.glob('rp_*.py')}
    assert not any(t['forced'] or t['final'] for t in jobs)
    for raw in (Z/'tasks').glob('*/jobs/*.json'):
        assert all(r['power']['ac']==1 for r in read(raw)['samples'])
    assert not (Z/'stop.json').exists()
    return jobs
def guard():
    assert __debug__ and power() and free()>90000000000 and not (Z/'closed.json').exists()
    physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
def prep():
    guard();rp_table12.RES=L;jobs=collect()
    report=read(L/'review.json');assert report['verified']
    for k,h in report['hashes'].items():assert sha(L/k)==h
    start=read(Z/'start.json');assert start['head']==BASE and start['contract']==sha(SPEC)
    scores=read(L/'scores.json');cfg=plan()
    ledger={f.relative_to(Z).as_posix():pin(f) for f in sorted(Z.rglob('*')) if f.is_file() and f.name not in EXCLUDED
         and f.name.endswith(('.json','.json.gz')) and len(f.relative_to(Z).parts)<=3 and f.relative_to(Z).parts[0] not in ('work','tasks','build')}
    cpu=sum(t['cpu'] for t in jobs)
    duty=Counter()
    for t in jobs:duty[t['module']]+=t['cpu']
    cost=dict(jobs=len(jobs),failed=sum(t['exit']!=0 for t in jobs),core_seconds=cpu,core_hours=cpu/3600,
        active_after=max(t['final'] for t in jobs),by_module=duty,roles=report['roles'],
        peak_mb=max(t['peak'] for t in jobs),min_free=min(t['free_min'] for t in jobs),start_free=start['start_free'],
        confirmation=read(Z/'confirm/arena.json')['wall'],natural=read(Z/'whole/games.json')['wall'] if cfg['j'] else 0,
        supply=obj(Z/'confirm/trips.json.gz')['wall'])
    csvout('jobs.csv',jobs);emit('cost.json',cost)
    index=rp_seal12.entries(Z,EXCLUDED)
    inv=stable(Z/'inventory.json.gz',index)
    out=dict(base=BASE,branch=start['branch'],policy=sha(POLICY),release=start['catalog'],weight=start['weight'],
        study=sha(SPEC),handoff='7404114b78a8112bbec92aa3ec79aaa23ff43d5b25edc77c35bc84429ae7b19c',
        salt=start['salt'],ledger=ledger,ac_start=start['ac'],ac_end=power(),from_time=start['start'],
        last_job=max(t['end'] for t in jobs),jobs=len(jobs),failed=cost['failed'],
        cpu=cpu,peak_mb=cost['peak_mb'],free_start=start['start_free'],free_min=cost['min_free'],
        active_after=cost['active_after'],files=len(index),bytes=sum(v[0] for v in index.values()),index=inv,
        effective='confirm/audit.json.gz',changed_policy=False,trained=True,bound=cfg,
        arena=report['roles']['confirm'],worlds=cfg['j'],promoted=False)
    emit('manifest.json',out)
    print({k:out[k] for k in ('files','bytes','cpu','jobs','failed','peak_mb','free_min','active_after','last_job')},flush=True)
def check_heavy(meta):
    assert rp_seal12.entries(Z,EXCLUDED)==obj(open_pin(meta['index']))
    for ref in meta['ledger'].values():open_pin(ref)
    assert len(collect())==meta['jobs']
def close():
    guard()
    meta=read(L/'manifest.json');check_heavy(meta)
    info=dict(index=meta['index'],source=source(),results=rp_seal12.entries(L,['archive.json']),base=BASE,
              closed=now().isoformat(),minutes=(now()-BEGIN).total_seconds()/60,free=free(),promoted=False)
    ref=put(Z/'closed.json',info)
    emit('archive.json',dict(closed=ref,meta=info))
def verify():
    physical()
    a=read(L/'archive.json');m=read(open_pin(a['closed']));assert m==a['meta']
    assert rp_seal12.entries(L,['archive.json'])==m['results'] and source()==m['source']
    meta=read(L/'manifest.json');assert m['index']==meta['index'];check_heavy(meta)
    print('verified',a['closed'],meta['jobs'],m['closed'],m['minutes'],free(),flush=True)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if sys.argv[1:]==['--prepare']:prep()
    elif sys.argv[1:]==['--seal']:close();verify()
    else:assert sys.argv[1:]==['--verify'];verify()
