"""OUTER-REPLAY-0 single-use research root and supervised runner."""
import os, sys, time, subprocess, shutil
from datetime import datetime, timedelta
from pathlib import Path
from hashlib import sha256
import orjson

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.with_name("outer-rl-2")))
import rl2_env as env
from rl2_env import infra, read, save, pin, open_pin, verify_backend, exclusive, ASSET, POLICY, BACKEND
HEAD = "a0ef953397499d2a5c52dc36fda952b0b93bdeb4"
JOB = env.JOB = infra.JOB = ASSET/"experiment-logs/outer-replay-0/pilot01"
START = env.START = infra.START = datetime.fromisoformat("2026-12-15T12:54:25+08:00")
END = env.END = infra.END = START + timedelta(minutes=120)
infra.HERE = HERE
CONTRACT = REPO/"docs/outer-replay-0-contract.md"
FLOOR = 100_000_000_000
if not __debug__:
    raise RuntimeError("Checks required")


def now():
    return datetime.now(END.tzinfo)


def sig(x):
    return sha256(orjson.dumps(x, option=orjson.OPT_SORT_KEYS)).hexdigest()


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def check():
    assert not any((JOB/f).exists() for f in ("stop.json", "closed.json"))
    assert now() < END and shutil.disk_usage(ASSET).free > FLOOR


def sample(m, name):
    s = m.sample()
    if s["free_bytes"] < 180_000_000_000 and not (JOB/"warning.json").exists():
        save(JOB/"warning.json", dict(stage=name, time=now().isoformat(), free=s["free_bytes"]))
    if (s["power"]["ac"] != 1 or s["free_bytes"] <= FLOOR) and not (JOB/"stop.json").exists():
        save(JOB/"stop.json", dict(stage=name, time=now().isoformat(), sample=s))
    return s


def main(module, *args):
    from monitoring import SystemMonitor
    import guard
    check()
    m = SystemMonitor()
    try:
        if module == "init":
            assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=REPO,text=True).strip() == HEAD
            verify_backend()
            JOB.mkdir(exist_ok=False, parents=True)
            s = sample(m, "init")
            check()
            save(JOB/"start.json", dict(base=HEAD, start=START.isoformat(), deadline=END.isoformat(),
                 time=now().isoformat(), contract=sha(CONTRACT), policy=sha(POLICY), backend=BACKEND,
                 processors=os.cpu_count(), python=sys.version, sample=s, floor=FLOOR))
            print(now(), END, s)
            return
        assert module.startswith("rp_") and module.isidentifier()
        cfg = read(JOB/"start.json")
        assert cfg["policy"] == sha(POLICY) and cfg["contract"] == sha(CONTRACT)
        out = JOB/"tasks"/(module+"-"+str(time.time_ns()))
        scratch = out/"temp"
        scratch.mkdir(parents=True)
        stop = END-timedelta(minutes=3)
        os.environ.update(FAST1_DEADLINE=stop.isoformat(), TP8_ARM="o96", TP8_AUDIT="1",
            TP71_TRACE="", TP71_QUEUE="0", TP6_MODE="reference", TP2_MODE="MEK",
            PYTHONDONTWRITEBYTECODE="1", TMP=str(scratch), TEMP=str(scratch))
        guard.HERE,guard.OUT,guard.RAW = HERE,out,out
        guard.win.resources = lambda path,gpu=False:sample(m,module)
        sample(m,module)
        check()
        save(out/"code.json", {p.name:sha(p) for p in HERE.glob("*.py")})
        print(now(),out.name,flush=True)
        code = guard.supervise(module,list(args))
        if code:
            raise SystemExit(code)
        print(next(out.glob("*.log")).read_text("utf8",errors="replace")[-1400:])
    finally:
        m.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
