"""Seal and read back the fixed fight qualification, without touching any paused work."""
from common import *
from concurrent.futures import ThreadPoolExecutor
import tables
def digest(p):
    assert p.is_file() and not p.is_symlink() and p.suffix!='.partial'
    return [p.stat().st_size,fh(p)]
def inventory(root,paths):
    ps=sorted(paths)
    assert ps and len(ps)==len(set(ps))
    with ThreadPoolExecutor(8) as pool:
        return {p.relative_to(root).as_posix():v for p,v in zip(ps,pool.map(digest,ps))}
def meters():
    jobs=[]
    for f in sorted((HOME/'meter').glob('*.jsonl')):
        rows=[orjson.loads(x) for x in f.read_bytes().splitlines()]
        z=rows[-1];a=z['args']
        if 'fixed' not in a or (a[0]=='recover' and a[1] not in ('restore-fixed','fixed-ready')):continue
        assert z['drained'] and z['active']==0
        jobs.append(dict(log=f.name,command=' '.join(a),exit=z['exit'],drained=z['drained'],wall=z['t']-rows[0]['t'],
            cpu=z['user']+z['kernel'],min_free=min(r['free'] for r in rows),peak_commit=max(r['jobPeakCommit'] for r in rows),
            min_ram=min(r['ram'] for r in rows),all_ac=all(x['ac']==1 for x in rows),write=z['write']))
    assert all(x['all_ac'] and x['min_free']>=70e9 for x in jobs)
    assert len([x for x in jobs if x['command'].startswith('recover ') and not x['exit']])==2
    return jobs
def fixed_files(jobs):
    folders=[T/'checkF',T/'pilotF4',T/'probe/fixed4',T/'restore-fixed',T/'build/r1',
        HOME/'sessions/fixed-ready',HOME/'regression/fixed-gates',HOME/'regression/fixed-isolation']
    files=[f for d in folders for f in d.rglob('*') if f.is_file()]
    files.extend(HOME/'meter'/j['log'] for j in jobs)
    files.extend(T/f for f in ('independent.json','resume-fixed.json','pause-user.json','stop-before-fixed-review.json','input-census.json'))
    # Include the engineering failure roster, separate from any qualified cases.
    for d in [T/'pilotF1',T/'pilotF2',T/'pilotF3',T/'smoke/fixed1',T/'smoke/fixed2',*[T/'probe'/('fixed'+str(i)) for i in range(1,4)]]:
        files.extend(f for f in d.rglob('*') if f.is_file() and f.suffix!='.partial')
    return files
def collect():
    from recover import consume
    ready=HOME/'sessions/fixed-ready'
    data=list(consume(ready,'train'))
    assert len(data)==8 and sum(len(x['training']) for x in data)==100
    assert not (T/'closed.json').exists()
    jobs=meters()
    for p in [T/'checkF',T/'pilotF4']:
        assert read(p/'drained.json')['version']==read(D/'qualification.json')['versions']['fixed']
    assert all(not v['trigger'] for v in tables.drift('checkF').values())
    tables.save('JOBS.csv',jobs)
    tests=read(HOME/'regression/fixed-gates/regression.json')
    tables.save('REGRESSION.csv',tests['passed'])
    put(D/'FIRST-BLOCK.json',read(ready/'first-block.json'))
    put(D/'FIXED-IDENTITY.json',read(T/'checkF/identity.json'))
    put(D/'REVIEW.json',dict(qualification=read(T/'independent.json'),
        restore=read(T/'restore-fixed/restored.json'),cache=tests['cache'],
        isolation=read(HOME/'regression/fixed-isolation/passed.json'),reverse=tables.drift('checkF')))
    z=inventory(HOME,fixed_files(jobs))
    h=put(T/'fixed-inventory.gz',z)
    print('fixed inventory',len(z),sum(y[0] for y in z.values()),h)
def finish():
    from recover import check_cert
    v=check_cert('fixed')
    assert not (T/'closed.json').exists()
    assert not (D/'SEAL.json').exists()
    assert (D/'REPORT.md').is_file()
    for line in (D/'handoff/SHA256SUMS.txt').read_text('utf8').splitlines():
        h,n=line.split();assert fh(D/'handoff'/n)==h
    z=read(T/'fixed-inventory.gz')
    assert inventory(HOME,(HOME/k for k in z))==z
    files=[p for directory in (D,H) for p in directory.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    light=inventory(R,files)
    end=dict(at=now(),base=base.git('rev-parse','HEAD'),scope='VERIFY-FAST-1 fixed fights only',version=v,
             inventory=fh(T/'fixed-inventory.gz'),assets=len(z),bytes=sum(x[0] for x in z.values()),
             host=guard(),light=sig(light),drained=True)
    assert end['base']==read(T/'checkF/identity.json')['base']
    h=put(T/'closed.json',end)
    put(D/'SEAL.json',dict(receipt=end,closed=h,files=light))
    print('closed',h,len(light),now())
def verify():
    z=read(D/'SEAL.json')
    assert read(T/'closed.json')==z['receipt'] and fh(T/'closed.json')==z['closed']
    assert z['receipt']['inventory']==fh(T/'fixed-inventory.gz')
    f=read(T/'fixed-inventory.gz')
    assert len(f)==z['receipt']['assets'] and sum(x[0] for x in f.values())==z['receipt']['bytes']
    assert inventory(HOME,(HOME/k for k in f))==f
    assert sig(z['files'])==z['receipt']['light']
    assert inventory(R,(R/k for k in z['files']))==z['files']
    print('verified',len(f),len(z['files']),now())
if __name__=='__main__':
    {'collect':collect,'finish':finish,'verify':verify}[sys.argv[1]]()
