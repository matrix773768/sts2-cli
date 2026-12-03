"""Start the expanded arm once every selected shard is available; reserve time for confirmation."""
import subprocess
from settings import *
from compact import COMPACT
def launch(script,*args):
    key=script.removesuffix(".py")+"-"+"-".join(args)
    stream=(LOG/(key+".log")).open("ab")
    try:return subprocess.Popen([sys.executable,HERE/script,*args],cwd=REPO,stdout=stream,stderr=subprocess.STDOUT)
    finally:stream.close()
def main():
    n=read(OUT/"scale-point.json")["increment"]
    expected=(65536+n)//16
    times={}
    while len(list(COMPACT.glob("*.pkl")))<expected:
        if time.time()>END-1800:raise TimeoutError("insufficient data before reserved training time")
        time.sleep(8)
    times["xl_start"]=time.time();save(OUT/"execution.json",times)
    xl=launch("train.py","B-XL")
    if xl.wait():raise RuntimeError("expanded training failed")
    times["xl_end"]=time.time()
    while not (OUT/"B-long-curve.json").exists() or read(OUT/"B-long-curve.json")[-1]["step"]<32768:
        if time.time()>END-1070:break
        time.sleep(3)
    panel=launch("native_panels.py")
    while not (OUT/"sealed.json").exists():
        if panel.poll() is not None:raise RuntimeError("sealing failed")
        time.sleep(1)
    diag=launch("dev.py")
    if panel.wait():raise RuntimeError("native panel failed")
    times["panel_end"]=time.time();save(OUT/"execution.json",times)
    p=launch("statistics_native.py","confirm");q=launch("statistics_native.py","milestone")
    if any([p.wait(),q.wait(),diag.wait()]):raise RuntimeError("analysis failed")
    times["analysis_end"]=time.time();save(OUT/"execution.json",times)
if __name__=="__main__":main()
