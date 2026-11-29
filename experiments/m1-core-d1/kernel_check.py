"""Compare D1 results to the pinned original L0.1 importer on pilot worlds."""
import subprocess
import time
from data import BUILD,CORE,E,EXE,HERE,W,read,save,seed,sha,json

def main():
    start=time.perf_counter()
    original=CORE.parent/"core-l01-build/target/release/synthetic.exe"
    assert sha(original)==read(HERE.parent/"m1-core-l01/evidence/freeze.json")["binary"]
    rs=read(E/"pilot-roots.gz");jobs=[dict(family=str(r["id"]),spec=r["spec"]|dict(seed=seed("pilot",r["id"],0))) for r in rs]
    path=BUILD/"kernel-check.json";path.write_text(json.dumps(jobs))
    keys=("status","terminal","opening","end","end_max","turn","steps","enemies","deck")
    def collect(exe):
        raw=subprocess.check_output([exe,W,path,"0","0","off"])
        return [[r[k] for k in keys] for r in map(json.loads,raw.splitlines())]
    assert collect(original)==collect(EXE)
    save("kernel-check.json",dict(seconds=time.perf_counter()-start,original=sha(original),d1=sha(EXE),
                                  worlds=len(jobs),matched=list(keys)))
if __name__=="__main__":main()
