"""Final accounting utilities, never start a collector or reopen a closed run."""
from domain5 import *
from rp_tables5 import RESULTS,small
from rp_pool5 import put5
import verify5


def retire():
    assert not (JOB/"closed.json").exists()
    pending=[p.name for p in (JOB/"tasks").iterdir() if not list(p.glob("jobs/*.json"))]
    assert len(pending)==1 and pending[0].startswith("rp_meter5-"),pending
    assert now()<DRAIN and not (JOB/"stop.json").exists()
    print(put5(JOB/"retire-meter.json",dict(t=now().isoformat(),task=pending[0],reason="all workload jobs closed")))


def close():
    sealed()
    check()
    assert not (JOB/"closed.json").exists()
    assert power() and now()<END
    assert not (JOB/"stop.json").exists()
    stats=read(RESULTS/"cost/resources.json")
    assert len(list((JOB/"tasks").iterdir()))==stats["jobs"]
    assert all(len(list(p.glob("jobs/*.json")))==1 for p in (JOB/"tasks").iterdir())
    verify5.verify(local=True,closed=False)
    filemap={p.relative_to(RESULTS).as_posix():sha(p) for p in sorted(RESULTS.rglob("*"))
                  if p.is_file() and p!=RESULTS/"manifest.json"}
    assert all(not p.endswith((".tmp",".stage",".part")) for p in filemap)
    manifest=small("manifest.json",filemap)
    assert manifest==sha(RESULTS/"manifest.json")
    code={p.name:sha(p) for p in sorted(HERE.iterdir()) if p.suffix in (".py",".rs")}
    space=shutil.disk_usage(ASSET).free
    assert space>FLOOR+SAFE and power() and now()<END
    res=dict(manifest=manifest,contract=sha(CONTRACT),code=code,base=HEAD,source=sha(RESULTS/"evidence/index.json"),
        jobs=stats["jobs"],cpu=stats["cpu_s"],drain=stats["drain"],active_after=0,free=space,t=now().isoformat(),
        t0=START.isoformat(),deadline=END.isoformat(),status="research only",automatic_promotion=False)
    print("manifest",manifest,"closed",res["t"],"free",space)
    print(put5(JOB/"closed.json",res))


if __name__=="__main__":
    {"retire":retire,"close":close}[sys.argv[1]]()
