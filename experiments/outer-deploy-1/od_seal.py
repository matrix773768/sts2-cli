"""Seal the dedicated local ledger after completed reviews. No deletion or scheduler."""
from od_tables import *
from od_run import lock as exclusive,plan
from od_identity import verify
def main():
    guard_files=['identity','pilot','original','parity','confirm','reverse','stop-after-deploy','lock']
    assert all((Y/(k+'.json')).is_file() for k in guard_files)
    assert not list((Y/'incidents').glob('*.json'))
    assert not list(Y.rglob('*.part'))
    assert verify()==load(Y/'identity.json')
    data=reviewed()
    for f,x in projections(data).items():assert (L/f).read_bytes()==x
    assert load(Y/'stop-after-deploy.json')['next']==None
    index={}
    for p in sorted(Y.rglob('*')):
        if p.is_file() and p.name not in ('closed.json','inventory.json.gz'):
            assert p.resolve().is_relative_to(Y.resolve())
            n=p.stat().st_size
            if p in (Y/'producer.lock',Y/'reader.lock'):
                # LockFile reserves the first byte past EOF. Read back after unlocking.
                assert n==0
                h=hashlib.sha256(b'').hexdigest()
            else:h=digest(p)
            index[p.relative_to(Y).as_posix()]=[n,h]
    stages={}
    samples=[load(Y/'start.json')['free'],load(Y/'lock.json')['space']]
    for name in ('original','parity','pilot','confirm','reverse'):
        q=load(Y/(name+'.json'))
        assert [(name,s,arm) for s,arm,*_ in q['rows']]==plan(name)
        for s,a,h,n,*_ in q['rows']:assert index[f'{name}/{s}-{a}.gz']==[n,h]
        samples.extend(r[2] for r in q['times'])
        stages[name]=dict(n=len(q['rows']),wall=q['wall'],active_cpu=sum(v[5] for v in q['rows'])/1e9,
               restored=sum(v[6] for v in q['rows']),bytes=sum(v[3] for v in q['rows']),sha=digest(Y/(name+'.json')))
    assert stages['confirm']['n']==3072 and stages['reverse']['n']==24
    heavy=Y/'inventory.json.gz'
    archive(heavy,gzip.compress(compact(index),mtime=0))
    samples.append(shutil.disk_usage(Y).free)
    usage=dict(files=len(index),before_index=sum(v[0] for v in index.values()),free_start=samples[0],
        free_end=samples[-1],sample_min=min(samples),sample_max=max(samples),review_worker_s=sum(load(p)['wall'] for p in (Y/'checks').glob('*.json')))
    final=dict(base=load(Y/'start.json')['base'],id=load(Y/'start.json')['id'],scope='ODP1',next=None,
         start=load(Y/'start.json')['utc'],end=time.time(),stages=stages,usage=usage,index=digest(heavy),
         promoted=False,pushed=False,extra_assays=0,training=False)
    put(Y/'closed.json',final)
    repo={p.relative_to(D).as_posix():digest(p) for p in sorted(D.rglob('*')) if p.is_file() and
          p.name!='receipt.json' and '__pycache__' not in p.parts}
    archive(L/'receipt.json',compact(dict(**final,closed=digest(Y/'closed.json'),repo=repo,
          root=Y.relative_to(A).as_posix(),total_bytes=usage['before_index']+heavy.stat().st_size+(Y/'closed.json').stat().st_size))+b'\n')
    print(stages,usage,digest(Y/'closed.json'))
if __name__=='__main__':
    with exclusive():
        with (Y/'reader.lock').open('a+b') as reader:
            import msvcrt
            reader.seek(0)
            msvcrt.locking(reader.fileno(),msvcrt.LK_NBLCK,1)
            main()
