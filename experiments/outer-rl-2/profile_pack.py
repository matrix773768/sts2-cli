"""Rebuild enemy cells, preserving the actual four-way native CRN blocks."""
from rl2_env import ASSET,HERE,JOB,POLICY,read,pin,open_pin,save,active
from hashlib import sha256
from collections import Counter
from time import perf_counter
import orjson
import gzip
import numpy as np

RANK=ASSET/"experiment-logs/rep23-rank-1"
DEST=JOB/"profile"
ROLES=("train","dev","confirm")


def check_inventory():
    projects=["m1-rep-20-outer-1","m1-rep-20-outer-3","m1-rep-22-act2-0","m1-rep-22-act2-1",
              "m1-rep-23-rank-0","m1-rep-23-rank-1","outer-rl-0","outer-rl-1","throughput-final"]
    manifest={}
    snapshot={}
    for project in projects:
        folder=HERE.with_name(project)
        path=next(folder.glob("external-index.*"),None)
        arch=read(folder/"archive.json")
        docs={p.name:sha256(p.read_bytes()).hexdigest() for p in (HERE.parents[1]/"docs").glob(project+"-*.md")}
        stats={}
        if project.startswith("outer-rl"):
            for p in folder.glob("*.json"):
                value=read(p)
                stats[p.name]=[len(value),sha256(p.read_bytes()).hexdigest()]
        files=read(path) if path else []
        if "rank" in project:
            manifest.update({r["path"]:r["sha256"] for r in files})
        if "policy" in arch and project.startswith("m1-rep"):
            assert arch["policy"]==sha256(POLICY.read_bytes()).hexdigest()
        snapshot[project]=dict(documents=docs,statistics=stats,index_count=len(files),archive=sha256(
            (folder/"archive.json").read_bytes()).hexdigest(),policy=arch.get("policy"))
    save(DEST/"inventory.json",snapshot)
    return manifest


def load_label(ref,manifest):
    assert ref["sha256"]==manifest[ref["path"]]
    return orjson.loads(gzip.decompress(open_pin(ref).read_bytes()))


def distribution(a):
    return {str(k):v for k,v in sorted(Counter(a).items())}


def collect():
    active()
    started=perf_counter()
    manifest=check_inventory()
    seen=set()
    seeds=set()
    all_rows={}
    stats={}
    for role in ROLES:
        meta=read(RANK/f"{role}-packed-v1/result.json")
        records=load_label(meta["index"],manifest)
        assert meta["complete"] and len(records)==meta["valid"]
        split={m["seed"] for m in records}
        assert not seeds&split
        seeds.update(split)
        enemies,counts,repeated,overlap=[],[],[],[]
        rows=[]
        full=replacement=death=0
        actual=Counter()
        for m in records:
            pieces=[]
            for a in m["assessments"]:
                r=load_label(a["label"],manifest)
                assert r["valid"] and r["proof"]==a["proof"] and r["menu"]["id"]==m["id"]
                assert r["proof"]["sha256"]==manifest[r["proof"]["path"]]
                src,alts,pool=(r["root"][k] for k in ("source","alternatives","pool"))
                pieces.extend(r["scenarios"])
            if m["previous"]:
                parent=load_label(m["previous"],manifest)
                assert parent["valid_full"] and parent["source"]==src and parent["alternatives"]==alts
                assert parent["menu"]==r["menu"]
                pieces.extend(v for v in parent["scenarios"] if v["scenario"]["mode"]=="full")
            assert len(alts)==4 and alts[3]==src and m["cards"][-1] is None
            for i,b in enumerate(alts[:3]):
                assert b["deck"]==src["deck"]+[m["cards"][i]]
                assert all(b[k]==v for k,v in src.items() if k not in ("deck","instances"))
            assert src["ascension"]==10 and src["act"]==m["act"] and src["max"]==m["max_hp"]
            cells={}
            for part in pieces:
                scenario=part["scenario"]
                key,enc,room=(scenario[k] for k in ("key","encounter","room"))
                assert key not in seen and scenario["mode"]=="full"
                assert enc in ([pool["boss"]] if room=="Boss" else pool[room.lower()])
                seen.add(key)
                replacement+=int(bool(scenario.get("replacement")))
                opts=part["options"]
                assert len(opts)==4
                for o in opts:
                    assert "technical" not in o and o["h"]==src["max"] and o["L"]==o["h"]-o["Y"]
                    assert (o["Y"]==0)==bool(o["death"])
                    death+=o["death"]
                full+=4
                tier=scenario["tier"]
                cell=cells.setdefault(enc,dict(tier=tier,keys=[],folds=[],loss=[]))
                assert cell["tier"]==tier
                cell["keys"].append(key)
                cell["folds"].append(scenario["fold"] if role!="train" else (len(cell["keys"])-1)%2)
                cell["loss"].append([o["L"] for o in opts])
                actual[tier]+=1
            enemies.append(len(cells))
            counts.extend(len(v["keys"]) for v in cells.values())
            both=sum(len(set(v["folds"]))==2 for v in cells.values())
            overlap.append(both)
            repeated.append(sum(len(v["keys"])>=2 for v in cells.values()))
            rows.append(dict(menu=m,region=src["region"],visits=src["monster_visits"],hp=src["hp"],pool=pool,cells=cells))
        assert list(meta["verified_conditions"])==[actual[t] for t in ("N","E","Boss")]
        stats[role]=dict(ancestors=len(split),menus=len(rows),battles=full,death=death,replacements=replacement,
            enemies_per_build=distribution(enemies),keys_per_cell=distribution(counts),distinct=len(set(
            e for m in rows for e in m["cells"])),repeated_per_build=distribution(repeated),
            both_folds_per_build=distribution(overlap),conditions=actual,source=pin(RANK/f"{role}-packed-v1/result.json"))
        all_rows[role]=rows
        print(role,full,np.mean(enemies),np.mean(overlap),flush=True)
    save(DEST/"cells.json.gz",all_rows)
    save(DEST/"coverage.json",dict(splits=stats,keys=len(seen),ancestors=len(seeds),cells=pin(DEST/"cells.json.gz"),
                                  wall_s=perf_counter()-started))


if __name__=="__main__":
    collect()
