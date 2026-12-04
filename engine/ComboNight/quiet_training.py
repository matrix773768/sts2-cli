"""The same two fixed optimizer milestones for both continuation-value challengers."""
from identity import *

def configure():
    path=OUT/"quiet-training-contract.json"
    if path.exists():return
    assert not (MODEL/"v1-main-last.pt").exists() and not (MODEL/"actor1-last.pt").exists()
    rows=read(OUT/"v1-mid-curve.json")["rows"]
    assert len(rows)>=2
    write(path,dict(epoch=time.time(),reason="Measured rate under revised quiet envelope; front-load supervised prefix fits while the full experience is produced and preserve whole-run confirmation.",
        measured_seconds_for_256_updates=rows[1]["seconds"]-rows[0]["seconds"],prefix_value_fights=16384,prefix_updates=4096,
        full_value_fights=65536,full_value_updates=4096,full_actor_updates=4096,actor_prefix_shards=512,actor_prefix_updates=4096,
        plans={"v1-main":dict(parent="v1-mid-best",steps=4096),"v1-aux":dict(parent="v1-auxprefix-best",steps=4096),"actor1":dict(parent="actor-prefix",steps=4096)},
        value_panel=["old","v1-small-best","v1-mid-best","v1-main-best","v1-main-2048","v1-main-4096","v1-aux-best","v1-aux-2048","v1-aux-4096"],
        initialization="At the full-data transition restore selected prefix weights, including continuation heads, then start a new optimizer and sampler. Within each milestone resume exact optimizer and sampler checkpoints."))

def plan(tag,steps,parent):
    path=OUT/"quiet-training-contract.json"
    if path.exists() and tag in read(path)["plans"]:
        p=read(path)["plans"][tag];return p["steps"],p["parent"]
    return steps,parent

def gpu_turn(tag):
    if tag=="v1-main" and (OUT/"quiet-training-contract.json").exists():
        target=LOG/"queue-quiet/q-v1-auxprefix.done";stamp=0
        while not target.exists():
            if time.time()-stamp>90:print("awaiting quiet GPU turn",flush=True);stamp=time.time()
            time.sleep(2)
        assert read(target)["exit"]==0,read(target)

if __name__=="__main__":configure()
