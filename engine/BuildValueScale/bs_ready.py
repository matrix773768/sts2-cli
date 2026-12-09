"""Run fixed-inventory fitting and sealed confirmation when production publishes its final receipt."""
import subprocess
import sys
from time import sleep,time

from bs_paths import HERE, OUT, REPO, deadline, read


def read_stop(progress):
    if not progress.exists():
        return "pending"
    with progress.open("rb") as stream:
        size=stream.seek(0,2)
        stream.seek(max(0,size-2048))
        tail=stream.read()
    return tail.rsplit(b'"stop":"',1)[-1].split(b'"',1)[0].decode("utf8")


def go():
    path=OUT/"production-progress.json"
    while read_stop(path) in {"pending","running"}:
        if time()>=deadline("fitting")-600:
            raise TimeoutError("No final production receipt before the fixed fitting boundary")
        sleep(20)
    stream=read(path)
    if stream["stop"]=="systemic_native_error":
        raise RuntimeError("Inspect the stopped production receipt before sealing the data")
    for role in ("dev","confirm"):
        ready=OUT/f"battle-{role}.json"
        while not ready.exists():
            if time()>=deadline("fitting")-600:
                raise TimeoutError(f"Required {role} receipt missing")
            sleep(20)
        assert read(ready)["counts"].get("verified",0)>0,role
    py=REPO.parent/"rep3e-build/venv/Scripts/python.exe"
    assert py.is_file()
    subprocess.run([py,HERE/"bs_paths.py","bs_train"],cwd=REPO,check=True)
    assert (OUT/"model-sealed.json").exists()
    subprocess.run([sys.executable,HERE/"bs_paths.py","bs_analysis"],cwd=REPO,check=True)


if __name__=="__main__":
    go()
