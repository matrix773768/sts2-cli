"""Check every family, measure root diversity and bind raw and feature shards."""
from collections import Counter, defaultdict
import hashlib
import json
from scale import CACHE, DATA, OLD, OLD_CACHE, OUT, START, assets, native, read, save, zipped

def digest(value):
    raw = json.dumps(value, separators=(",",":"),sort_keys=True).encode()
    return hashlib.sha256(raw).hexdigest()

def inventory(paths, cache_dir, expected):
    seen = set()
    builds = set()
    cards, floors, bosses, statuses, counts = (Counter() for _ in range(5))
    indexes, menus = [], []
    for p in paths:
        raw = zipped(p)
        families = defaultdict(list)
        for row in raw["rows"]:
            families[row["world"]].append(row)
        assert len(families) == raw["n"]
        for world, rows in families.items():
            assert world not in seen
            seen.add(world)
            root, *branches = rows
            part = native.split(world)
            assert root["fork"] is None and all(r["split"] == part for r in rows)
            counts[part+"/natural"] += 1
            counts["decisions"] += len(root["rows"])
            statuses[part+"/natural/"+root["status"]] += 1
            if not branches:
                continue
            branches.sort(key=lambda r:r["fork"][1])
            step = branches[0]["fork"][0]
            row = next(z for z in root["rows"] if z["step"] == step)
            baseline = row["action"]
            assert [b["fork"][1] for b in branches] == list(range(len(row["opts"])))
            assert all(b["fork"][0]==step and b["fork"][2]["base"]==baseline for b in branches)
            actual = branches[baseline]
            assert (root["status"],root["end"],root["steps"]) == (actual["status"],actual["end"],step+actual["steps"])
            pre = row["pre"]
            bank = root["cards"]
            signature = digest([sorted(digest(bank[i]) for i in pre["deck"]), sorted(pre["relics"]), pre["potions"], pre["slots"]])
            builds.add(signature)
            counts[part+"/menus"] += 1
            bosses[pre["boss"]] += 1
            floors[str(pre["floor"])] += 1
            offered = []
            for post,b in zip(row["opts"],branches,strict=True):
                assert post["deck"][:len(pre["deck"])] == pre["deck"]
                added = [bank[i]["kind"] for i in post["deck"][len(pre["deck"]):]]
                cards.update(added)
                offered.append(added)
                counts[part+"/branches"] += 1
                statuses[part+"/cf/"+b["status"]] += 1
            menus.append(dict(world=world,step=step,split=part,boss=pre["boss"],floor=pre["floor"],build=signature,
                              offered=offered,actions=row["menu"],base=baseline,outcomes=[b["status"] for b in branches]))
        cached = cache_dir/(p.stem+".pkl")
        indexes.append(dict(first=raw["start"],n=raw["n"],raw=assets.entry(p),cache=assets.entry(cached)))
    assert seen == set(expected)
    return dict(worlds=len(seen),counts=counts,statuses=statuses,root_boss=bosses,root_floor=floors,
                offered_card_frequency=cards,distinct_offered_cards=len(cards),distinct_root_builds=len(builds)), indexes, menus

def main():
    old_index = read(OLD/"data-index.json")
    old_paths = [assets.verify(x) for x in old_index["shards"]]
    old,old_shards,old_groups = inventory(old_paths, OLD_CACHE, range(native.START,START))
    new,new_shards,new_groups = inventory(sorted((DATA/"natural").glob("*.gz")),CACHE, range(START,START+49152))
    groups = old_groups+new_groups
    assert len(set(g["world"] for g in groups)) == len(groups)
    files = {}
    for name, data in [("shards",old_shards+new_shards),("roots",groups)]:
        path = DATA/(name+"-index.json.gz")
        save(path,data)
        files[name] = assets.entry(path)
    counts = Counter(old["counts"])+Counter(new["counts"])
    save(OUT/"data-index.json",dict(old=old,increment=new,files=files,worlds=65536,counts=counts,
        menus=len(groups),branches=sum(len(g["actions"]) for g in groups),
        distinct_builds=len({g["build"] for g in groups}),
        distinct_cards=len(set(old["offered_card_frequency"])|set(new["offered_card_frequency"])),
        source="REP-11A rep11a.exe for natural and CF, rep11a_live4.exe for deployment. Frozen IDs in 11A model-index.json."))
if __name__=="__main__":main()
