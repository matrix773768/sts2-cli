"""Seal the effective pool and all evidence, including superseded and failed attempts."""
from diversity import *
import rp_seal12
DOC=REPO/'docs/outer-diversity-1-results.md'
EXCLUDED=('closed.json','inventory.json.gz')
def source():
    code=[p for p in D.iterdir() if p.is_file()]
    def digest(p):
        if p in (DESIGN,DOC) or p.name in ('README.md','.gitattributes'):
            return hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        return sha(p)
    return {p.relative_to(REPO).as_posix():digest(p) for p in [DESIGN,DOC,*code]}
def collect():
    rp_seal12.JOB=Z
    jobs=rp_seal12.jobs()
    assert len(jobs)==len(list((Z/'tasks').iterdir())) and all(t['free_min']>105000000000 for t in jobs)
    assert {t['module'] for t in jobs if t['exit']==0}>={p.stem for p in D.glob('rp_*.py')}
    assert not any(t['forced'] or t['final'] for t in jobs)
    assert not (Z/'stop.json').exists()
    return jobs
def guard():
    assert __debug__ and power() and free()>105000000000 and not (Z/'closed.json').exists()
    physical()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==BASE
def prep():
    guard()
    jobs=collect()
    report=read(L/'review.json')
    assert report['verified'] and report['index']==pin(Z/'index.json')
    assert report['totals']['readbacks']==524288 and report['valid']+4*report['hold']==524288
    start=read(Z/'start.json')
    files=[p.name for p in sorted(Z.glob('*.json'))]+['build/ready.json','build/readback.json','reference.zip']
    ledger={k:pin(Z/k) for k in files}
    assert ledger['reference.zip']['sha256']==start['zip']
    index=rp_seal12.entries(Z,EXCLUDED)
    inv=dump(Z/'inventory.json.gz',index)
    out=dict(base=BASE,branch=start['branch'],policy=sha(POLICY),release=start['release'],
        study=sha(SPEC),seed=start['seed'],ledger=ledger,ac_start=start['ac'],ac_end=power(),from_time=start['start'],
        last_job=max(t['end'] for t in jobs),jobs=len(jobs),failed=sum(t['exit']!=0 for t in jobs),
        cpu=sum(t['cpu'] for t in jobs),peak_mb=max(t['peak'] for t in jobs),free_start=start['free'],free_min=min(t['free_min'] for t in jobs),
        active_after=max(t['final'] for t in jobs),files=len(index),bytes=sum(v[0] for v in index.values()),index=inv,
        effective='pool.json',changed_policy=False,trained=False,combats=0,promoted=False)
    table('jobs.csv',jobs)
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
