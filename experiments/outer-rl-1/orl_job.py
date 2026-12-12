"""Local immutable job and source bindings, independent of previous runs."""
from contextlib import contextmanager
from datetime import datetime
from hashlib import sha256
import msvcrt
import os
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.with_name("outer-rl-0")
sys.path.insert(0, str(OLD))
from rl_backend import ASSET, POLICY, open_pin, pin, read, save

JOB = ASSET/"experiment-logs/outer-rl-1/20261212-0733"
BASE = "c052a5853e271451015ca0f5e7435b908d7bd12b"
START = datetime.fromisoformat("2026-12-12T07:33:00+08:00")
END = datetime.fromisoformat("2026-12-12T15:33:00+08:00")
BACKEND = read(OLD/"backend.json")


@contextmanager
def exclusive(label):
    assert label.isascii() and label.replace("-", "").isalnum()
    locks = JOB/"locks"
    locks.mkdir(exist_ok=True)
    with (locks/(label+".lock")).open("a+b") as f:
        if not f.tell():
            f.write(b"1")
            f.flush()
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def verify_backend():
    policy = read(POLICY)
    assert sha256(POLICY.read_bytes()).hexdigest() == read(OLD/"archive.json")["policy_sha256"]
    for ref in (policy["engine"], policy["jb"], policy["b40"], *policy["outside"].values()):
        open_pin(ref)
    for key in ("legacy","collector","proof","boundary","wire","parent"):
        open_pin(BACKEND[key])


if __name__ == "__main__":
    verify_backend()
    from monitoring import SystemMonitor
    monitor = SystemMonitor()
    try:
        sample = monitor.sample()
        print(sample["power"], sample["free_bytes"])
        assert sample["power"]["ac"] == 1 and sample["free_bytes"] > 150_000_000_000
    finally:
        monitor.close()
    assert datetime.now(END.tzinfo) < END
    JOB.mkdir(parents=True, exist_ok=False)
    save(JOB/"start.json",dict(start=START.isoformat(),deadline=END.isoformat(),base=BASE,
        official_sha256=sha256(POLICY.read_bytes()).hexdigest(),backend=BACKEND,
        free_bytes=shutil.disk_usage(ASSET).free,pid=os.getpid()))
