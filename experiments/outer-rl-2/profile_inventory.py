"""Independent inventory counts, deliberately not appended to the RANK corpus."""
from collections import Counter,defaultdict
from hashlib import sha256
import gzip
import orjson
from profile_pack import ASSET,HERE,DEST,active,read,save,open_pin,distribution


class Count:
    def __init__(self):
        self.keys=defaultdict(set)
        self.enemies=defaultdict(set)
        self.common=defaultdict(set)
        self.sources=set()
        self.total=0

    def add(self,seed,state,mode,enc,key,identity):
        base=sha256(orjson.dumps(state,option=orjson.OPT_SORT_KEYS)).hexdigest()
        group=seed,base,mode
        self.enemies[group].add(enc)
        self.keys[group,enc].add(key)
        self.common[seed,identity,mode,enc,key].add(base)
        self.sources.add(seed)
        self.total+=1

    def result(self):
        return dict(n=self.total,ancestors=len(self.sources),roots=len(self.enemies),
            conditions=sum(map(len,self.keys.values())),encounters_per_root=distribution(map(len,self.enemies.values())),
            keys_per_enemy=distribution(map(len,self.keys.values())),matched_views=distribution(map(len,self.common.values())))


def unpack(ref):
    return orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))


def main():
    counts=defaultdict(Count)
    d=HERE.with_name("m1-rep-20-outer-3")
    for role in ("confirm","dev","marginal","relic"):
        rows=read(d/f"battle-plan-{role}.json.gz")
        receipt=read(d/f"battle-{role}.json")
        if receipt["counts"].get("verified")!=len(rows):
            continue
        for r in rows:
            mode="full" if r["h"]==r["public"]["max"] else "actual"
            counts["BV3/"+role+"/"+mode].add(r["seed"],r["public"],r["h"],r["enc"],r["key"],r["unit"])
    for project,marker in [("m1-rep-22-act2-0","/act2-query-v2/completed/"),("m1-rep-20-outer-1","/first/labels/")]:
        index=read(next(HERE.with_name(project).glob("external-index.*")))
        for j,ref in enumerate(r for r in index if marker in r["path"]):
            if not j%100:
                active()
                print(project,j,flush=True)
            r=unpack(ref)
            role=ref["path"].split("/")[-2]
            name="Hive" if role=="completed" else "BV1/"+role
            rows=r["evidence"] if "evidence" in r else [r["proof"]]
            for proof in rows:
                if not proof["verified"]:
                    continue
                q=proof["query"]
                assert proof["hp"]>=0 or not proof["win"]
                mode="full" if q["hp"]=="full" or q["hp"]==proof["entry"]["source"]["max"] else "actual"
                counts[name+"/"+mode].add(proof["seed"],proof["entry"]["source"],proof["entry"]["entry_hp"],
                    q["enc"],q["key"],role)
    save(DEST/"inventory-detail.json",dict(source_counts={k:v.result() for k,v in counts.items()},
         BV3_training=read(d/"training-progress.json")["train"]["populations"]))


if __name__=="__main__":
    main()
