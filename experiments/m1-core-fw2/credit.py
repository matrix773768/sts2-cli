"""FW2 changes only the advantages on noncombat decisions within an accepted run."""
from pathlib import Path
import importlib.util

src=Path(__file__).resolve().parents[1]/'m1-core-fw1/ppo.py'
spec=importlib.util.spec_from_file_location('fw1_ppo',src)
atomic=importlib.util.module_from_spec(spec)
spec.loader.exec_module(atomic)
Policy=atomic.Policy
update=atomic.update

def phase_id(name):
    h=2166136261
    for b in name.encode():h=((h^b)*16777619)&0xffffffff
    return h%8192

COMBAT=phase_id('Combat')

def outside_gae(episode):
    # Each interval starts at the outside decision and ends immediately before
    # the next one. The final interval includes the action reaching terminal.
    next_value=tail=interval_reward=0.
    for d in reversed(episode):
        interval_reward+=d[7]
        if d[0][0]!=COMBAT:
            tail=interval_reward+next_value-d[6]+.97*tail
            d[8]=tail
            next_value=d[6]
            interval_reward=0.

def read(path,scale,episodes,mode='outside'):
    data=atomic.read(path,scale)
    offset=0
    for task,n in episodes:
        rows=data[offset:offset+n]
        assert len(rows)==n and all(d[3]==int(task=='C') for d in rows)
        if task!='C' and mode=='outside':outside_gae(rows)
        for d in rows:d.append(task)
        offset+=n
    assert offset==len(data)
    return data
