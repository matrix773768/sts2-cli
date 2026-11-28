"""Compare new OS processes with the same workload in an already initialized Rust worker."""
import argparse
import json
import pathlib
import subprocess
import tempfile
import time
p=argparse.ArgumentParser()
p.add_argument("binary",type=pathlib.Path)
p.add_argument("output",type=pathlib.Path)
a=p.parse_args()
rows=[]
with tempfile.TemporaryDirectory() as folder:
    for i in range(11):
        for count in (0,1):
            start=time.perf_counter_ns()
            cmd=[str(a.binary.resolve()),"C","1011",str(count),str(pathlib.Path(folder)/f"{i}-{count}.jsonl")]
            data=subprocess.check_output(cmd)
            elapsed=time.perf_counter_ns()-start
            rows.append(dict(count=count,wall_ns=elapsed,run_ns=json.loads(data)["elapsed_ns"] if data else None))
a.output.write_text(json.dumps(rows,indent=2),encoding="utf8")
