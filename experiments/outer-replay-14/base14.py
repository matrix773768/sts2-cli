"""Offline only. Use the prior Windows process-tree supervisor with a separate root and clock."""
from pathlib import Path
import sys,time,os,shutil,subprocess,gzip,json
HOME=Path(__file__).resolve().parent
B13=HOME.with_name('outer-replay-13b')
R12=HOME.with_name('outer-replay-12')
sys.path.insert(0,str(R12))
import domain12 as d
OLD=d.JOB
HIST13=OLD.parents[1]/'outer-replay-13b/main'
study=OLD.parents[1]/'outer-replay-14/main'
start=d.datetime.fromisoformat('2026-12-17T17:26:43+08:00')
end=start+d.timedelta(hours=3)
for mod in (d,d.base,d.base.env,d.base.infra):
    mod.JOB=study
    mod.HERE=HOME
    mod.START=start
    mod.END=end
    mod.FLOOR=110000000000
d.CUTOFF=end-d.timedelta(seconds=1500)
d.DRAIN=end-d.timedelta(seconds=240)
d.HEAD='4c3b7fdc619804d4be8d2e9838ab2ae5a721d07c'
d.base.CONTRACT=d.CONTRACT=HOME/'reference/REPLAY14.md'
from domain12 import *
OLD=HIST13.parents[1]/'outer-replay-12/night-v3'
sys.path.insert(0,str(HOME))
from rp_table12 import RES,publish,emit,table,array
from rp_register7 import fast
assert JOB==study and RES==HOME/'results' and OLD!=JOB and FLOOR==110000000000
META=read(JOB/'start.json')
PREVHASH='6c4f3cd3aadc1ab61d000e51f897953af4c4af2bd0b24d41a18e3675a5c9b8ec'
POLHASH='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
ORDER=HIST13/'training/ordered.json.gz'
LAST=B13/'results'
PLAN14=RES/'paired-indices.json'
LOCK14=RES/'protocol.json'
def elapsed():return time.monotonic()-META['mono']
def safe(training=True,reserve=500000000):
    assert __debug__ and now()<(CUTOFF if training else END)
    assert elapsed()<(9300 if training else 10800)
    assert not (JOB/'stop.json').exists() and not (JOB/'closed.json').exists()
    assert power() and shutil.disk_usage(JOB).free>FLOOR+2000000000+reserve
def atomic(p,write):
    safe(False)
    p.parent.mkdir(parents=True,exist_ok=True)
    assert not p.exists()
    tmp=p.with_suffix('.'+str(time.time_ns())+'.stage')
    with tmp.open('xb') as f:
        write(f)
        f.flush()
        os.fsync(f.fileno())
    tmp.rename(p)
    return sha(p)
def put(p,x):
    blob=orjson.dumps(x,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
    if p.name.endswith('.gz'):blob=gzip.compress(blob,compresslevel=5,mtime=0)
    return atomic(p,lambda f:f.write(blob))
def fixed():
    assert META['clean'] and META['base']==HEAD and META['policy']==sha(POLICY)==POLHASH
    assert sha(CONTRACT)=='ee9c3eea15b8ad94d9caae2e483d151ad42551acdb376d7313387bb0657b504a'
    for line in (HOME/'reference/SHA256SUMS.txt').read_text().splitlines():
        h,n=line.split()
        assert sha(HOME/'reference'/n)==h
    assert sha(HIST13/'closed.json')==META['prev']==PREVHASH
    assert sha(OLD/'closed.json')==read(LAST/'legacy_integrity.json')['old12']
    info=read(HIST13/'closed.json')
    assert info['manifest']==sha(LAST/'manifest.json') and not info['active_after']
    assert info['policy']==POLHASH
    assert read(LAST/'identity.json')['ordered']==sha(ORDER)
    assert sha(LAST/'membership.json.gz')=='9939fddb4969f1a9599f6d6ba3621cb27b0dd4341bca94e430dd475cd314db70'
    assert all(sha(B13/k)==h for k,h in info['code'].items())
    assert all(sha(R12/k)==h for k,h in read(OLD/'closed.json')['code'].items())
    assert sha(HIST13/'design/unscored.json.gz')==read(LAST/'identity.json')['public']
    assert sha(PLAN14) and read(PLAN14)['source_sha256']==sha(LAST/'membership.json.gz')
def supervise():
    mod=sys.argv[1]
    assert (HOME/(mod+'.py')).is_file() and mod.startswith('rp_')
    late=mod in ('rp_read14','rp_report14','rp_audit14','rp_meter14')
    safe(not late,1000000000)
    fixed()
    base.END=(DRAIN if late else CUTOFF)+timedelta(minutes=3)
    original=base.sample
    def sample14(m,name):
        x=original(m,name)
        if x['free_bytes']<=112000000000 and not (JOB/'stop.json').exists():
            save(JOB/'stop.json',dict(module=name,at=now().isoformat()))
        return x
    base.sample=sample14
    main(*sys.argv[1:])
if __name__=='__main__':supervise()
