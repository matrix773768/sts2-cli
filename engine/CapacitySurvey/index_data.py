"""Seal immutable split indices and check the public prefix join for every example."""
from collections import Counter, defaultdict
from survey import *
from candidates import fingerprint
from reader import sha256, samples, index_digest
from survey_panels import exclusions


def ref(path):
    return dict(path=path.relative_to(OUT).as_posix(), bytes=path.stat().st_size, sha256=sha256(path))


def main():
    worlds=defaultdict(set); families=defaultdict(set); public=set(); excluded=exclusions()
    grid=defaultdict(Counter); features=defaultdict(list); meta={}; counts=Counter()
    for part in ("learning","validation"):
        manifest=dict(version=1, partition=part, asset_directory="experiment-logs/"+NAME, grid=GRID, shards=[])
        for shard in sorted((OUT/"shards"/part).glob("*.json.gz")):
            prefix_path=OUT/"prefixes"/part/shard.name; prefix=gz(prefix_path)
            groups=gz(shard)["groups"]; source=groups[0]["spec"]["source"]
            assert len(prefix)==len(groups)==8
            entry=dict(source=source, worlds=[], attempts=0, data=ref(shard),prefix=ref(prefix_path))
            for g in groups:
                s=g["spec"]; w=s["world"]; fam=s["family"]; ctx=prefix[str(w)]
                assert ctx["map"] and ctx["anchor"]==s["anchor"] and w not in excluded and split(w)==s["part"]==part
                assert w not in worlds[part]; worlds[part].add(w);families[part].add(fam)
                rs=g["attempts"];p=g["pool"]
                assert len(rs)==19 and len({(a["arm"],a["rep"]) for a in rs})==19
                r=rs[0]; b=p["boards"][r["start"]];run_state=p["context"][r["start_context"]]
                assert bool(ctx["combat_prefix"])==(s["kind"]=="C")
                key=fingerprint([s["kind"],s["root"]["enc"],b,run_state,ctx["map"],r["start_flags"]])
                assert key not in public;public.add(key)
                features["hp"].append(b["hp"]);features["bag"].append(sum(n for _,n in b["bag"]))
                for k in ("hand","discard","exhaust","powers","relics","potions"):features[k].append(len(b[k]))
                entry["worlds"].append(w);entry["attempts"]+=len(rs)
                for a in rs:
                    if a["arm"]!="C":continue
                    key=f"{source}/{part}/{s['kind']}/{a['rep']}"
                    grid[key].update(dict(n=1,strict=int(a["strict"]),win=int(a["early_win"]),death=int(not a["alive"]),
                        damage=a["effects"]["damage"],loss=a["effects"]["player_hit_loss"]))
            counts[part+"/main"]+=entry["attempts"];manifest["shards"].append(entry)
        if part=="learning":
            for path in sorted((OUT/"plain").glob("*.json.gz")):
                blob=gz(path);s=blob["spec"]; w=s["world"];fam=s["family"]
                assert w not in worlds[part]|excluded and split(w)==s["part"]==part
                assert s["anchor"]==blob["public_prefix"]["anchor"] and blob["public_prefix"]["map"]
                assert len({(r["rep"],r["game"]) for r in blob["attempts"]})==len(blob["attempts"])==576
                worlds[part].add(w);families[part].add(fam)
                entry=dict(source="posterior",worlds=[w],attempts=len(blob["attempts"]),data=ref(path))
                counts[part+"/posterior"]+=entry["attempts"];manifest["shards"].append(entry)
        save(RESULT/(part+"-index.json"),manifest)
        meta[part]=dict(shards=len(manifest["shards"]),worlds=len(worlds[part]),families=len(families[part]),
            file=part+"-index.json",sha256_lf=index_digest(RESULT/(part+"-index.json")))
    assert not worlds["learning"]&worlds["validation"] and not families["learning"]&families["validation"]
    save(RESULT/"data-index.json",dict(partitions=meta,counts=counts,main_distinct_public=len(public),
        features={k:dict(min=min(v),max=max(v),nonzero=sum(x>0 for x in v)) for k,v in features.items()},
        grid=GRID,reader="engine/CapacitySurvey/reader.py",excluded_known_worlds=len(excluded),
        cross_partition_world_overlap=0,cross_partition_family_overlap=0))
    save(RESULT/"fixed-grid.json",grid)


def test():
    info=js(RESULT/"data-index.json");rows={}
    for part in info["partitions"]:
        n=0
        for x in samples(part,index=RESULT,asset_root=OUT.parents[1],verify=True):
            n+=1
            d=x["assignment"]["goal"];e=x["effects"];pre=x["start"]
            assert pre["run"]["map"] and x["end"]["board"]["hp"]-pre["board"]["hp"]==e["hp_recovery"]-e["player_hit_loss"]
            assert x["strict"]==(x["alive"] and e["damage"]>=d[0] and e["player_hit_loss"]<=d[1] if d else None)
            assert len(x["events"])==len(x["steps"])+(pre["kind"]=="C")
            assert x["events"][0]["from_board"]==pre["board"] and x["events"][-1]["to_board"]==x["end"]["board"]
            if d:
                a=l=0
                for i,event in enumerate(x["events"]):
                    t=i-(pre["kind"]=="C")
                    if t>=0:assert list(x["steps"][t]["remaining"])==[max(0,d[0]-a),d[1]-l]
                    a+=event["damage"];l+=event["loss"]
        assert n==sum(v for k,v in info["counts"].items() if k.startswith(part+"/"))
        rows[part]=n
    # Reject a wrong digest without trusting a readable gzip payload.
    from reader import read_asset
    entry=js(RESULT/"learning-index.json")["shards"][0]["data"]
    try:read_asset(OUT,dict(entry,sha256="0"*64),True)
    except ValueError:pass
    else:raise AssertionError("wrong digest accepted")
    save(RESULT/"reader-acceptance.json",dict(samples=rows,strict_and_dynamic_checked=True,negative_hash_rejected=True))


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="test":test()
    else:main()
