"""One closed set of jobs. Rebind the old runtime before importing any clients."""
from pathlib import Path
from datetime import datetime,timedelta
import sys,os,ctypes,shutil
# The repository's pre-existing cu130 venv shares the base CPython ABI.
# Use its torch first. Append the base dependencies only for missing orjson.
try:
    import orjson
except ModuleNotFoundError:
    assert sys.prefix!=sys.base_prefix
    sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'))
    import orjson
BASE=Path(__file__).resolve().parent
PREV,ONE,TWO,THREE,FOUR=[BASE.with_name("outer-replay-"+str(k)) for k in range(5)]
sys.path[:0]=list(map(str,(FOUR,THREE,TWO,ONE,PREV)))
import rp_env as base
PRIOR=base.JOB
OLD=PRIOR.parents[1]/"outer-replay-1/first"
SECOND,THIRD,FOURTH=[PRIOR.parents[1]/f"outer-replay-{k}/main" for k in range(2,5)]
FIVE=BASE.with_name("outer-replay-5")
FIFTH=PRIOR.parents[1]/"outer-replay-5/night"
sys.path.insert(0,str(FIVE))
SIX=BASE.with_name("outer-replay-6")
SIXTH=PRIOR.parents[1]/"outer-replay-6/main"
sys.path.insert(0,str(SIX))
SEVEN=BASE.with_name("outer-replay-7")
SEVENTH=PRIOR.parents[1]/'outer-replay-7/main'
sys.path.insert(0,str(SEVEN))
EIGHT=BASE.with_name('outer-replay-8')
EIGHTH=PRIOR.parents[1]/'outer-replay-8/main'
sys.path.insert(0,str(EIGHT))
NINE=BASE.with_name('outer-replay-9')
NINTH=PRIOR.parents[1]/'outer-replay-9/main'
sys.path.insert(0,str(NINE))
TEN=BASE.with_name("outer-replay-10")
TENTH=PRIOR.parents[1]/'outer-replay-10/main'
sys.path.insert(0,str(TEN))
base.HEAD="d13e83484f6a07e6cd6e05fee5d7ae8f9bea3b80"
base.START=base.env.START=base.infra.START=datetime.fromisoformat("2026-12-16T21:13:24+08:00")
base.END=base.env.END=base.infra.END=base.START+timedelta(minutes=120)
base.JOB=base.env.JOB=base.infra.JOB=PRIOR.parents[1]/"outer-replay-11/main"
base.HERE=base.infra.HERE=BASE
base.CONTRACT=base.REPO/"docs/outer-replay-11-contract.md"
base.FLOOR=110_000_000_000
for k in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[k]="1"
from rp_env import *
sys.path.insert(0,str(BASE))
for k in ("domain10","domain9","domain8","domain7","domain6","domain5","domain4","domain3","cradle"):
    sys.modules[k]=sys.modules[__name__]
HIST=THREE/"results"
VERSION="stage2"
CUTOFF=END-timedelta(minutes=24)
DRAIN=END-timedelta(minutes=6)
CAP=6_500_000_000
SAFE=2_000_000_000
def sealed():
    assert sha(TENTH/'closed.json')=='59b2babd599436a75419a9c2b41891e4b88540c812312077832b4c6eba835f5f'
    receipt=read(TENTH/'closed.json')
    assert sha(TEN/'results/manifest.json')==receipt['manifest'] and sha(TENTH/'inventory.json.gz')==receipt['inventory']
    for name,h in receipt['code'].items():assert sha(TEN/name)==h
    assert sha(NINTH/'closed.json')=='cee4212e229f55eeae38abaa68cbf46fe715969fdc6fa071c9cd7ce2352007e0'
    prev=read(NINTH/'closed.json')
    assert sha(NINE/'results/manifest.json')==prev['manifest'] and sha(NINTH/'inventory.json.gz')==prev['inventory']
    for name,h in prev['code'].items():assert sha(NINE/name)==h
    assert sha(EIGHTH/'closed.json')=='c22cd94ffe6cd5e541593ca5f94f9574010c534784599a8714f63c02ca0ded10'
    assert sha(EIGHT/'results/manifest.json')==read(EIGHTH/'closed.json')['manifest']
    assert sha(EIGHTH/'inventory.json.gz')==read(EIGHTH/'closed.json')['inventory']
    for name,h in read(EIGHTH/'closed.json')['code'].items():assert sha(EIGHT/name)==h
    assert sha(SEVENTH/'closed.json')=='e6ec47bd3495f96ec3b81c92af2fcf0139f7078ec566766e5ec9b7095af530a7'
    assert sha(SEVEN/'results/manifest.json')==read(SEVENTH/'closed.json')['manifest']
    assert sha(SIXTH/"closed.json")=="9ebc5065239ae421ad162640119b5db0a05b96f823bf627de46df42cea0ad5b9"
    assert sha(SIX/"results/manifest.json")==read(SIXTH/"closed.json")["manifest"]
    assert sha(FIFTH/"closed.json")=="0726ae6bfcba7d76fed4ff25bf276eb08df3e3dd9cba68c83b4b9706ef5e9b5f"
    assert sha(FIVE/"results/manifest.json")==read(FIFTH/"closed.json")["manifest"]
    for src,code,ref in [(FOURTH,FOUR,"adfdf0aa45d142c9fbf5dabc50ab136711ebd3bb31ee45dcc6f8ae6d1f2b6091"),
                         (THIRD,THREE,"4487e0e6ed33ab4eaa44892a12780a269eb969c41b2eac7c6f2fe1c165db2141"),
                         (SECOND,TWO,"e65ca398d58952ee959f5572f20abac6365616ec7c83830ca4247d7470d004b6")]:
        assert sha(src/"closed.json")==ref
        assert sha(code/"results/manifest.json")==read(src/"closed.json")["manifest"]
    spec=read(SECOND/VERSION/"backend.json")
    assert spec==read(HIST/"engineering/stage2/backend.json")
    for k in ("collector","proof3"):
        open_pin(spec[k])
    return spec


def old(name,repo=THREE):
    f=repo/"results"/name
    assert sha(f)==read(repo/"results/manifest.json")[name]
    return read(f)


def power():
    buf=ctypes.create_string_buffer(12)
    return bool(ctypes.windll.kernel32.GetSystemPowerStatus(buf)) and buf.raw[0]==1


def gate(reserve=0,production=True):
    check()
    if production:
        assert now()<CUTOFF
    assert power()
    space=shutil.disk_usage(ASSET).free
    assert space>FLOOR+SAFE+reserve
    if (JOB/"meter.json").exists():
        # Windows can deny a new reader briefly while the atomic replacement
        # closes its last handle. Retry the identical path, never use a stale fallback.
        for attempt in range(16):
            try:
                m=read(JOB/"meter.json")
                break
            except (PermissionError,FileNotFoundError):
                if attempt==15:
                    raise
                time.sleep(.025*(attempt+1))
        assert power() and shutil.disk_usage(ASSET).free>FLOOR+SAFE+reserve
        assert m["ac"]
        if time.time()-m["epoch"]>=90:
            # A busy compiler can starve an Idle-priority scan. Close the gate
            # until a synchronous resample; the supervising Job samples AC and disk too.
            from rp_watch5 import measure
            used=measure(JOB.parent)[0]+measure(BASE)[0]
            assert used+reserve<CAP and power() and shutil.disk_usage(ASSET).free>FLOOR+SAFE+reserve
        assert m["logical"]+reserve<CAP
    return space


def idle():
    k=ctypes.windll.kernel32
    assert k.SetPriorityClass(ctypes.c_void_p(-1),0x40)


if __name__=="__main__":
    spec=sealed()
    module=sys.argv[1]
    if module=="init":
        assert power() and not JOB.exists() and sha(CONTRACT)=="97a25ff77c6f78d3ead08064fa25302ea50883839f4552a7ffb2b78e5bb52256"
        main("init")
        check()
        save(JOB/VERSION/"backend.json",spec)
        save(JOB/'stage7b/backend.json',read(SEVENTH/'stage7b/backend.json'))
        assert sha(SEVENTH/'inventory.json.gz')==read(SEVENTH/'closed.json')['inventory']
        for k,h in read(SEVEN/'results/manifest.json').items():
            assert sha(SEVEN/'results'/k)==h
        for k,h in read(SEVENTH/'closed.json')['code'].items():assert sha(SEVEN/k)==h
        for k,h in read(EIGHT/'results/manifest.json').items():assert sha(EIGHT/'results'/k)==h
        native=read(EIGHTH/'stage8b/backend.json')
        for k in ('collector','proof3'):open_pin(native[k])
        save(JOB/'stage8b/backend.json',native)
        save(JOB/"limits.json",dict(dispatch=CUTOFF.isoformat(),workers=DRAIN.isoformat(),end=END.isoformat(),
            planning_cpu_h=18,first_free=shutil.disk_usage(ASSET).free,target=CAP,soft=FLOOR,floor=100000000000,
            reserve=SAFE,warning=180000000000,protected=[p.name for p in (PREV,ONE,TWO,THREE,FOUR,FIVE,SIX,SEVEN,EIGHT,NINE,TEN)]))
    else:
        assert spec==read(JOB/VERSION/"backend.json")
        assert module.startswith("rp_") and (HERE/(module+".py")).is_file()
        gate(0,False)
        # rp_env.main deducts another three minutes for teardown.
        base.END=DRAIN+timedelta(minutes=3)
        original_sample=base.sample
        prev=[]
        def rate(m,name):
            s=original_sample(m,name)
            t=time.time()
            if prev:
                s["volume_net_write_per_s"]=round((prev[1]-s["free_bytes"])/max(.001,t-prev[0]))
            prev[:]=[t,s["free_bytes"]]
            s["reserved_tail_bytes"]=SAFE
            s["until_drain_s"]=round(DRAIN.timestamp()-t)
            if s["free_bytes"]<=FLOOR+SAFE and not (JOB/"stop.json").exists():
                save(JOB/"stop.json",dict(time=now().isoformat(),stage=name,sample=s))
            return s
        base.sample=rate
        main(*sys.argv[1:])
