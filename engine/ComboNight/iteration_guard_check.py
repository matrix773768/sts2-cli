"""Verify a successful optional stage and a timed-out child before using the confirmation-reserve guard."""
from identity import *
import tempfile
import iterate

def check():
    with tempfile.TemporaryDirectory(dir=LOG) as d:
        root=Path(d);iterate.OUT=root;iterate.LOG=root
        for name,seconds,payload in (("finish",30,"print(123)"),("timeout",2,"import time;time.sleep(30)")):
            write(root/"iteration-decision.json",dict(measured_budget=dict(reserve_seconds=END-time.time()-seconds)))
            try:iterate.step(name,sys.executable,"-c",payload)
            except TimeoutError:assert name=="timeout"
            row=read(root/"iteration-steps"/(name+".json"))
            assert (row["exit"]==0)==(name=="finish") and row["end"]-row["start"]<10
            if name=="timeout":assert row["reason"]=="confirmation reserve"
        write(OUT/"iteration-guard-check.json",dict(normal_exit=True,timeout_tree_drained=True,deadline_protected=True))

if __name__=="__main__":check()
