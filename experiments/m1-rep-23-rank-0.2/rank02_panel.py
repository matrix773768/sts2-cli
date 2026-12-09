"""Seal natural coverage and condition streams using only pre-battle fields."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256

from run import BASE, POLICY, RANK0, RANK01, SLOTS, open_pin, output, pin, read, save, sha
from rank_inventory import read_gzip

REGIONS = ("Overgrowth", "Underdocks", "HIVE")
STAGES = ("early", "middle", "late")
PILOT = {("case-01", 10), ("case-01", 17), ("case-08", 25)}
MASK = (1 << 64) - 1


def random_word(*parts):
    payload = "|".join(map(str, ("REP-23-RANK-0.2/v1", *parts)))
    return int.from_bytes(sha256(payload.encode()).digest()[:8], "little")


def uniform(upper, *parts):
    limit = (1 << 64) // upper * upper
    attempt = 0
    while True:
        value = random_word(*parts, attempt)
        if value < limit:
            return value % upper
        attempt += 1


def mix(value):
    value = ((value ^ (value >> 30)) * 0xbf58476d1ce4e5b9) & MASK
    value = ((value ^ (value >> 27)) * 0x94d049bb133111eb) & MASK
    return value ^ (value >> 31)


def blocks(panel, menu, source, pool, count):
    weak = source["monster_visits"] < (2 if menu["act"] == 2 else 3)
    ordinary = "weak" if weak else "normal"
    for tier, kind in (("N", ordinary), ("E", "elite")):
        encounters = sorted(set(pool[kind]))
        assert encounters
        for index in range(count):
            fields = (panel, menu["id"], tier, index)
            block = uniform(1 << 61, *fields, "block")
            yield dict(tier=tier, room=kind.title(), mode="full", fold=index//(count//2),
                       index=index, block=block, enc=encounters[uniform(len(encounters), *fields, "enc")],
                       keys=[mix(block*SLOTS+i) for i in range(SLOTS)],
                       slot=uniform(SLOTS, *fields, "slot"))


def coverage(row):
    menu = row["menu"]
    return dict(region=row["source"]["region"], stage=menu["stage"], size=len(row["source"]["deck"]),
                defense=menu["defense_count"], attack=sum(bool(x and x["card_type"]=="Attack")
                                                          for x in menu["cards"]),
                defense_op=sum(menu["defense"]), seed=menu["seed"])


def select(candidates, used):
    selected = []
    for region in REGIONS:
        for stage in STAGES:
            stage_rows = [r for r in candidates if (r["coverage"]["region"], r["coverage"]["stage"])
                          == (region, stage) and r["coverage"]["seed"] not in used]
            assert len(stage_rows) >= 2
            pairs = ((a, b) for a in stage_rows for b in stage_rows if a["coverage"]["seed"]!=b["coverage"]["seed"])
            def score(pair):
                a, b = (r["coverage"] for r in pair)
                return (bool(a["attack"]) + bool(b["defense_op"]),
                        bool(a["defense_op"]) != bool(b["defense_op"]),
                        abs(a["defense"] - b["defense"]), abs(a["size"] - b["size"]),
                        random_word("panel-order", *(r["menu"]["id"] for r in pair)))
            picks = max(pairs, key=score)
            selected.extend(picks)
            used.update(r["coverage"]["seed"] for r in picks)
    return selected


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--condition-domain", default="physical-top-v2")
    args = cli.parse_args()
    history_ref = RANK01/"witness-v1/plan.json"
    truth_ref = RANK01/"reliability-v1/result.json"
    confirm_ref = RANK0/"confirm-v1/result.json"
    history, truth, confirm = map(read, (history_ref, truth_ref, confirm_ref))
    roots = []
    for entry in history["roots"]:
        root = {key:entry[key] for key in ("menu", "source", "alternatives", "pool")}
        roots.append(dict(root, group="history", coverage=coverage(root)))
    truth_rows = read_gzip(truth["cases"])
    assert [r["menu"]["id"] for r in roots] == [r["menu"]["id"] for r in truth_rows]
    previous_keys = {s["scenario"]["key"] for r in truth_rows for k in ("keys","historical") for s in r[k]}
    possible = []
    for manifest in confirm["records"]:
        if not manifest["valid"]:
            continue
        entry = read_gzip(manifest["menu"])
        possible.append(dict({k:entry[k] for k in ("menu","source","alternatives","pool")},
                             ref=manifest["menu"], proof=manifest["proof"], group="natural",
                             coverage=coverage(entry)))
        previous_keys.update(s["scenario"]["key"] for s in entry["scenarios"])
    roots.extend(select(possible, {r["menu"]["seed"] for r in roots}))
    counts = Counter()
    for index, root in enumerate(roots):
        root["index"] = index
        menu, src, pool = (root[k] for k in ("menu","source","pool"))
        root["formal"] = list(blocks(args.condition_domain+"/formal",menu,src,pool,16))
        if (menu.get("review_case"),menu["floor"]) in PILOT:
            root["pilot"] = list(blocks(args.condition_domain+"/pilot",menu,src,pool,8))
        counts[root["group"],src["region"]]+=1
    all_keys = [key for r in roots for stage in ("formal","pilot") for block in r.get(stage, [])
                for key in block["keys"]]
    assert len(all_keys) == len(set(all_keys)) and not previous_keys.intersection(all_keys)
    assert sum(bool(r.get("pilot")) for r in roots)==3
    for binary in ("binary","verifier"):
        open_pin(history[binary])
    save(output()/"plan.json",dict(base=BASE, policy=sha(POLICY), key_domain=args.condition_domain,
         history=pin(history_ref), truth=pin(truth_ref),
         confirm=pin(confirm_ref), count={"/".join(k):v for k,v in counts.items()},
         binary=history["binary"],verifier=history["verifier"], roots=roots))
    print(dict(counts), "keys", len(all_keys), "disjoint reference keys",len(previous_keys),flush=True)


if __name__=="__main__":
    main()
