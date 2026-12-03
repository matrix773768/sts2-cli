"""Start development and native panels after selection is frozen, then archive."""
import subprocess
from contract import *
def launch(script,*args):
    with (LOG/(script.removesuffix(".py")+"-"+"-".join(args)+".log")).open("ab") as log:
        return subprocess.Popen([sys.executable,HERE/script,*args],cwd=REPO,stdout=log,stderr=subprocess.STDOUT)
def run():
    while not (OUT/"training-end.json").exists():
        logfile=REPO.parent/"rep11d-train.log"
        if logfile.exists() and "Traceback (most recent call last)" in logfile.read_text(encoding="utf8",errors="replace")[-6000:]:
            raise RuntimeError("training process failed; verify preserved latest before any fallback")
        if now()>CUTOFF+30:raise TimeoutError("training-end receipt absent")
        time.sleep(10)
    from native_eval import seal,run_panel
    seal()
    diag=launch("development.py")
    times={}
    times["confirm"]=run_panel("confirm",CONF,16384)
    c=launch("native_stats.py","confirm")
    times["milestone"]=run_panel("milestone",MILE,1024)
    m=launch("native_stats.py","milestone")
    save(OUT/"panel-clock.json",times)
    codes=[p.wait() for p in [c,m,diag]]
    if any(codes):raise RuntimeError(f"analysis processes exited {codes}")
    save(OUT/"analysis-end.json",dict(finished=now()))
if __name__=="__main__":run()
