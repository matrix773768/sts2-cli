"""Access the published v0.113.0.1 graph and joint spawn distribution."""
from pathlib import Path
import gzip
import json
from functools import lru_cache
from .encoder import POWER,template

ARCHIVE=Path(__file__).resolve().parents[2]/"experiments/m1-core-d11/evidence/catalog.gz"

@lru_cache(maxsize=1)
def read_catalog(path=ARCHIVE):
    with gzip.open(path,"rt") as f:
        catalog=json.load(f)
    if catalog["version"]!="enemy-rules-v0.113.0.1":raise ValueError("Unexpected catalog version")
    return catalog

def mechanism(encounter):
    entry=read_catalog()["entries"][encounter]
    entities={}
    for world in entry["worlds"]:
        for enemy in world:
            key=enemy["species"],enemy["graph"]
            if key not in entities:
                entities[key]=template(key[0],entry["graphs"][key[1]])
    return dict(act=entry["act"],variant=entry["variant"],joint_spawn_samples=entry["worlds"],
                entities=entities,passive_rules=POWER)
