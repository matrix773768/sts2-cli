"""Order the study by saved prerequisites and preserve primary units on resumption."""
from paths import *
import subprocess
def call(name,*args):
    cmd=[sys.executable,"-X","utf8",str(HERE/name),*map(str,args)]
    print("start",datetime.now().isoformat(),args,flush=True)
    subprocess.run(cmd,check=True)
    print("complete",datetime.now().isoformat(),args,flush=True)
def await_job(name):
    token=LOG/"queue"/(name+".done")
    while not token.exists():time.sleep(1)
    assert read(token)["exit"]==0,name
if __name__=="__main__":
    action=sys.argv[1]
    if action=="development":
        await_job(sys.argv[2]);await_job("freeze-pins");await_job("dev-alpha0")
        if not (OUT/"native-gate.json").exists():call("gates.py","native")
        for label in ["0.1","0.25","0.5","H"]:call("panels.py","battle","dev","dev",48,label)
    elif action=="confirm":
        await_job(sys.argv[2]);call("evaluate.py","pipeline")
    elif action=="diagnose":
        while not (OUT/"formal-seal.json").exists():time.sleep(2)
        call("diagnostics.py")

