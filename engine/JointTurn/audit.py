"""Validate derived diagnostics and render figures after the formal worker tree drains."""
from common import *
from collections import Counter

def coverage():
    from joint_features import ident
    import numpy as np
    result={}
    for split in ("train","dev"):
        total=Counter()
        for pa in sorted((RAW/"actor-data-full"/split).glob("*/*.npz")):
            with np.load(pa) as r:
                nums=r["r"][:,:,1]
                total["simple_draw_states"]+=int(np.count_nonzero(np.any(nums==ident("belief/simple_draw"),1)))
                total["states"]+=len(nums)
            total.update(read(pa.with_suffix(".json"))["coverage"])
        result[split]=dict(total)
    write(OUT/"public-feature-coverage.json",result)
def main():
    while True:
        done=list(OUT.glob("job-confirm-*.json"))
        if any(read(x)["drained"] and read(x)["exit"]==0 for x in done):break
        if time.time()>END-240:return
        time.sleep(10)
    failures={}
    for file in ("actor_eval.py","diagnose.py"):
        if time.time()>END-210:break
        rc=subprocess.run([sys.executable,"-u",HERE/file]).returncode
        if rc:failures[file]=rc
    if time.time()<END-140:
        coverage()
        python=Path.home()/"anaconda3/python.exe"
        rc=subprocess.run([python,HERE/"render.py"]).returncode
        if rc:failures["render.py"]=rc
    write(OUT/"supplemental-status.json",dict(failures=failures,timeout=time.time()>=END-210))
if __name__=="__main__":main()
