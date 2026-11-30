import os
import json
import subprocess
import sys
from throughput import EXE,OUT,SCRATCH,WORK,prior

prior.pin(prior.cores()[0])
graph=sys.argv[1]
results=[]
# The fixture reader needs the panel root. The report goes in a separate file.
for rep in range(3):
    rows={}
    for all_ports in ((True,False) if rep%2==0 else (False,True)):
        env=os.environ.copy()
        if all_ports:env["REP3D_ALL_PORTS"]="1"
        exe=EXE.with_name("rep3d-factor.exe")
        subprocess.run([exe,"factor",SCRATCH/"panel",WORK],check=True,env=env)
        rows["all" if all_ports else "senders"]=json.loads((SCRATCH/"panel/factor.json").read_bytes())
    results.append(rows)
prior.save(OUT/("factor-"+graph+".json"),results)
