"""Wait for the trainer to stop, then finish the locked comparisons within the same deadline."""
import subprocess
from night_inputs import *
from control import bounded

def execute():
    end=deadline("deadline")
    while not ((LOG/"supervisor.json").exists() and
               (read(LOG/"supervisor.json")["exit"]==0 or (LOG/"authorize-final.json").exists())):
        if time.time()>end-180:raise TimeoutError("no closed training generation")
        time.sleep(10)
    cuda=REPO.parent/"rep3e-build/venv/Scripts/python.exe"
    for name,python,margin in (("seal_final",cuda,160),("confirm",sys.executable,120),("ledger",sys.executable,80),("archive_results",sys.executable,45)):
        if time.time()>end-margin:raise TimeoutError(name)
        rc=bounded([str(python),"-u",str(HERE/(name+".py"))],end-margin,LOG/(name+".log"))
        if rc:raise RuntimeError(f"{name} failed ({rc})")
    save(LOG/"confirmed.json",dict(time=time.time(),lock=assets.entry(LOG/"confirm-lock.json")))
if __name__=="__main__":execute()
