"""Restore the four historical *public* roots, stopping before an unverifiable L0 decision."""
import gzip
import json
import time
from evaluate import HERE,CORE,W,E,sha,read,gzwrite
import sys
import os

infra=CORE.parent/"sts2-infra"
os.environ["HOTSEARCH_BUILD"]=str(infra/"logs/hotsearch-h5")
sys.path.insert(0,str(infra/"engine/HotSearch"))
from client import Client

def main():
    start=time.perf_counter()
    old=HERE.parent/"m1-core6b1/evidence"
    assert sha(old/"prefixes.gz")==read(old/"panel.json")["prefixes"]
    prefixes=json.load(gzip.open(old/"prefixes.gz"))
    records=[]
    client=Client(W/"case-probe")
    try:
        for name in ["A","B1","B2","B3"]:
            p=prefixes[name]
            obs=client.call("open",spec=p["spec"])
            for step in p["steps"]:
                assert obs["view"]==step["observation"]["view"]
                obs=client.call("step",index=step["index"])
            assert obs["facts"]==p["root"]["facts"] and obs["view"]==p["root"]["view"]
            f=obs["facts"]
            records.append(dict(case=name,seed=p["spec"]["seed"],view=obs["view"],prefix_steps=len(p["steps"]),
                hp=f["hp"],block=f["block"],energy=f["energy"],turn=f["turn"],hand=f["hand"],enemies=f["enemies"],menu=f["actions"],
                bag=f["belief"],exact_public_root=True,l0_status="unscored: instance modifiers/keywords, intent history and max energy lack verified L0 mapping"))
    finally:client.close()
    gzwrite("human-cases.gz",dict(elapsed=time.perf_counter()-start,roots=records))

if __name__=="__main__":main()
