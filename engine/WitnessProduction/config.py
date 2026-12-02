"""Frozen world partition and paths for the REP-9B.1 release."""
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"WitnessPipeline"))
from pipeline import produce
from common import REPO, assets, read, write, fight, digest, WORK as OLD
from build import EXE
from archive import Archive
OUT = assets.resolve("experiment-logs/rep9b1-production-v1")
OUT.mkdir(parents=True,exist_ok=True)
FIRST = 3720910000
WORLDS = 12288
SALT = "rep9b1/world-family/frozen/212f87d/v1"

def split(seed):
    key = hashlib.sha256(f"{SALT}/{seed}".encode()).digest()
    return "validation" if int.from_bytes(key[:8],"big")%5==0 else "learning"

def held_worlds():
    lib=json.loads((REPO/"experiments/m1-rep-7b/library.json").read_bytes())["worlds"]
    lock=json.loads(assets.resolve("experiment-logs/rep7b1-night-final-01/lock.json").read_bytes())
    held=set(lib["dev"]+lib["confirm"]+lock["full"]+lock["donors"]+[84700000,84700012])
    for name in ("panel","panel-rare"):
        held.update(r["seed"] for r in read(REPO/f"experiments/m1-rep-6b/{name}.json.gz"))
    return held

def save_json(path,data):
    temp=path.with_suffix(".writing")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    temp.replace(path)

def freeze():
    held=held_worlds()
    course=read(OLD/"course-roots.json.gz")
    family={}
    for r in course:
        prior=family.setdefault(r["ancestor"],r["seed"])
        assert prior==r["seed"],"cross-world ancestor requires union before assignment"
    old={r["seed"] for r in course}
    fresh=set(range(FIRST,FIRST+WORLDS))
    assert fresh.isdisjoint(held|old)
    data=dict(salt=SALT,rule="uint64_be(SHA256(salt+'/'+decimal world)[:8]) % 5 == 0 is validation",
              held=sorted(held),new_world_start=FIRST,new_world_count=WORLDS,
              old_world_partition={s:split(s) for s in sorted(old) if s not in held},
              held_legacy_worlds=sorted(old&held),legacy_families=len(family))
    path=OUT/"partition.json"
    if path.exists():assert json.loads(path.read_bytes())==json.loads(json.dumps(data))
    else:save_json(path,data)
    return data

if __name__=="__main__":freeze()
