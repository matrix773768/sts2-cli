"""Run a phase per fresh subprocess. Close the study only after independent rereads."""
from os0_env import *
import subprocess


def call(script,*args):
    subprocess.run([sys.executable,"-u",str(HERE/(script+".py")),*args],check=True,cwd=REPO)


def campaign(role):
    assert role in ("pilot","dev","confirm","wide")
    safe()
    if role=="confirm":
        lock=read(ROOT/"freeze.json")
        assert lock["primary"]==64 and lock["margin"]==0 and (ROOT/"key-audit.json").exists()
        end=time.monotonic()+3600
        while not (ROOT/"battles/dev1/resources.json").exists():
            assert time.monotonic()<end and not (ROOT/"stop.json").exists()
            assert not any((ROOT/"battles/dev1").glob("*failure.json"))
            time.sleep(10)
        assert all((ROOT/"battles"/f"dev{i}"/"result.json").exists() for i in range(2))
    plans=sorted((ROOT/"plans").glob(role+"*.json.gz"))
    assert plans
    for path in plans:
        name=path.name.split(".")[0]
        result=ROOT/"battles"/name/"result.json"
        if not result.exists():
            print("launch",name,datetime.now(TZ).isoformat(),flush=True)
            call("os0_run",name)
        assert read(result)["panel"]==pin(path)
    print("phase complete",role,datetime.now(TZ).isoformat(),flush=True)


def verify(roles):
    for role in roles:
        for path in sorted((ROOT/"plans").glob(role+"*.json.gz")):
            name=path.name.split(".")[0]
            home=ROOT/"battles"/name
            while not (home/"resources.json").is_file():
                if (ROOT/"stop.json").exists() or any(home.glob("*failure.json")):
                    raise RuntimeError(name)
                time.sleep(15)
            if not (ROOT/"audits"/path.name).is_file():
                call("os0_env","os0_audit",name)


if __name__=="__main__":
    if sys.argv[1]=="audit":
        verify(sys.argv[2:])
    else:
        for role in sys.argv[1:]:
            campaign(role)
