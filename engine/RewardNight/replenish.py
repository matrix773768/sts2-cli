"""Prefetch late entrants on distinct worlds, paced by actual PPO progress."""
from night_inputs import *
from supply import generate

def replenish():
    base=4015000000
    assert CFG["training_worlds"][0]<base<CFG["training_worlds"][1]
    policy=None
    while time.time()<deadline("train_stop")-45 and not (LOG/"supervisor.json").exists():
        latest=max((int(p.name[:6]) for p in (LOG/"updates").glob("*.json.gz")),default=0)
        desired=base+32*max(0,latest-64)
        if policy is None:
            next_seed=base
            while (LOG/"supply/training_worlds"/f"{next_seed}.json.gz").exists():next_seed+=32
        if next_seed>=desired:
            time.sleep(4);continue
        milestones=sorted(MODEL.glob("period-*/index.json"),key=lambda p:int(p.parent.name.split("-")[-1]))
        folder=milestones[-1].parent if milestones else MODEL/"restored-pilot"
        pin=read(folder/"index.json")["files"]["capacity.bin"]
        assert assets.verify(pin)==folder/"capacity.bin"
        policy=pin["sha256"]
        with workers(folder,4) as w:
            for _ in range(16):
                if next_seed>=desired or time.time()>deadline("train_stop")-45 or (LOG/"supervisor.json").exists():break
                assert not (LOG/"supply/training_worlds"/f"{next_seed}.json.gz").exists() and next_seed+31<=CFG["training_worlds"][1]
                generate(w,"training_worlds",next_seed,32,policy,late_only=True);next_seed+=32
if __name__=="__main__":replenish()
