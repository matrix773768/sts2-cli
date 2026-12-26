"""Read-only b2 metadata review and development gate. No combat dependencies."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from types import MappingProxyType

REPO = Path(__file__).resolve().parents[2]
LOG = REPO.parent / "sts2-assets/experiment-logs"
RECEIPT = REPO / "docs/panel-access-1/receipt.json"
NIGHT = "combat-night-20261224/run01/"
POOL = NIGHT + "pool/b2/"
DL = "combat-deep-lethal-1/run01/"
VIEW = "panel-access-1/run01/"
HOLDS = "panel-access-1/holds-v2.txt"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, sha):
    data = path.read_bytes()
    check(hashlib.sha256(data).hexdigest() == sha, f"SHA-256 mismatch: {path.name}")
    return data


def rows(data):
    return csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)


def identities(roles, roster):
    """Resolve seed, master and low32 across all roles before projecting entries."""
    allowed, owners = {}, {}
    check(set(roles) == {"fixed_development", "prior_development", "do_not_open",
                         "late_roots_only", "engineering", "unused_for_fit"}, "role schema")
    for role, group in roles.items():
        for kind, i, seed, master, low in group:
            check(isinstance(master, str) and int(master) % 2**32 == low, "master/low32")
            for alias in (master, str(seed), str(low)):
                check(alias not in owners, "ambiguous donor or alias")
                owners[alias] = master
            if role == "fixed_development":
                allowed[master] = ("od1-fresh", i, seed)
            elif role == "prior_development" and kind == "fight":
                allowed[master] = ("deep1", i, seed)
    deep = {k: set(map(tuple, roles[k])) for k in ("do_not_open", "prior_development")}
    for kind, worlds in roster.items():
        for i, world in enumerate(worlds):
            role = "prior_development" if kind in ("fight", "root") and i < 384 else "do_not_open"
            # Compare by identity, independent of the order of the role files.
            deep[role].remove((kind, i, world["seed"], world["master"], world["low32"]))
    check(not any(deep.values()), "DEEP-1 protection")
    return allowed


def load_dev(*, report=False):
    """Return an immutable entry -> donor map only after the full audit succeeds."""
    rec = json.loads(RECEIPT.read_bytes())
    hashes = rec["logs_sha256"]
    doc = {p: pinned(REPO / p, h) for p, h in rec["repo_sha256"].items()}
    data = {p: pinned(LOG / p, h) for p, h in hashes.items()}

    def obj(name):
        return json.loads(gzip.decompress(data[name]) if name.endswith(".gz") else data[name])

    check({p.name for p in (LOG / DL).parent.iterdir() if p.is_dir()} == {"run01"}
          and not (LOG / DL / "lock.json").exists()
          and obj(DL + "dev-closed.json")["acceptance"] == "paused", "recheck DL1 reservations")
    initial = json.loads(doc["docs/combat-optimal-5/INITIAL.json"])["initial"]
    base = initial["assets_and_baseline_hashes"]
    done = obj(POOL + "done.json")
    index = POOL + "bound-v12/bound-32768.csv"
    check(obj(POOL + "verified.json")["sha"] == hashes[POOL + "done.json"] == base["index"]
          and done["donors"] == hashes[POOL + "map.gz"]
          and done["files"]["bound-32768.csv"] == hashes[index], "b2 chain")
    check(obj(NIGHT + "protocol.json")["sha_roles"] == hashes[NIGHT + "roles.gz"] == base["roles"],
          "original roles")
    roles = obj(NIGHT + "roles.gz")
    allowed = identities(roles, obj("combat-deep-1/run01/roster.gz")["worlds"])
    sources = obj(POOL + "map.gz")
    raw = list(rows(data[index]))
    check(len(raw) == len({r["entry_key"] for r in raw}) == 32768, "b2 keys")
    scope = {}
    for rank, r in enumerate(raw, 1):
        check(r["rank"] == str(rank), "b2 rank")
        if r["act"] == "1" and r["room"] in ("Weak", "Normal"):
            w = r["world_key"]
            check(w in allowed and tuple(sources[w][:3]) == allowed[w], "protected or unknown donor")
            origin, i, _ = allowed[w]
            check(r["origin"] == origin and r["source_ref"] == f"{origin[0]}:{i}", "source")
            scope[r["entry_key"]] = r
    worlds = {r["world_key"] for r in scope.values()}
    check((len(scope), len(worlds)) == (8192, 2401), "scope")

    check(base["reserved"] == obj(DL + "open.json")["groups"], "DL1 registry")
    groups, direct = {}, {}
    for name in ("dev", "eligible", "whole"):
        path = DL + name + ".gz"
        items = obj(path)
        keys = {r["entry_key"] for r in items}
        donors = {r["world_key"] for r in items}
        check([hashes[path], len(keys), len(donors)] == base["reserved"][name]
              and len(keys) == len(items) and all(raw[int(r["rank"]) - 1] == r for r in items),
              "DL1 index " + name)
        check(all(donors.isdisjoint(old) for old in groups.values()), "DL1 donor overlap")
        groups[name], direct[name] = donors, len(keys & scope.keys())

    split = obj("combat-optimal-5/run01/split.gz")
    check(split.keys() == worlds and initial["donor_split_hash"] ==
          hashes["combat-optimal-5/run01/split.gz"], "OPTIMAL-5 split")
    old = {r["entry"]: r for r in rows(doc["docs/combat-optimal-5/COVERAGE.csv"])}
    check(old.keys() == scope.keys(), "parent entries")
    held = set(data[HOLDS].decode("utf-8-sig").splitlines())
    check(held <= worlds, "unresolved hold")
    dev, counts = {}, Counter()
    for v in rows(data[VIEW + "roles-v2.csv"]):
        entry = v["entry"]
        r = scope.pop(entry)
        w = r["world_key"]
        tag = "eligible" if w in groups["eligible"] else "whole" if w in groups["whole"] else "outside_two_groups"
        domain = split[w]
        check(domain in ("dev", "transfer", "excluded") and
              (domain == "excluded") == (tag != "outside_two_groups"), "old domain")
        expected = dict(entry=entry, donor=w, rank=r["rank"], room=r["room"],
                        source=r["origin"], encounter=r["enc"], domain=domain)
        check(all(old[entry][k] == value for k, value in expected.items()), "parent projection")
        expected["old_domain"] = expected.pop("domain")
        role = "HOLD" if w in held else "DEV_ONLY"
        check(v == dict(expected, dl1=tag, role=role), "entry, donor or role mismatch")
        counts[f"{r['room']}/{tag}/{role}"] += 1
        if v["role"] == "DEV_ONLY":
            dev[entry] = w
    check(not scope and set(dev.values()) == worlds - held, "incomplete view")
    summary = obj(VIEW + "summary.json")
    check(summary == dict(index_sha256=rec["candidate_sha256"], view_sha256=hashes[VIEW + "roles-v2.csv"],
                          additional_holds_sha256=hashes[HOLDS], dev_entries=len(dev),
                          dev_donors=len(worlds - held), not_for_confirmation_donors=len(worlds),
                          by_room_dl1_role=dict(counts)), "summary")
    if report:
        excluded = json.loads(gzip.decompress(doc["docs/combat-deep-1/deep-exclude.gz"]))
        print(json.dumps(dict(summary, direct_entries=direct, holds=len(held),
                              dl1_donors={k: len(worlds & g) for k, g in groups.items()},
                              prior_donors=dict(Counter(split.values())),
                              prior_entries=dict(Counter(r["domain"] for r in old.values())),
                              deep_exclusion_overlap=len(worlds & {str(x[1]) for x in excluded["rows"]})),
                         indent=2))
    return MappingProxyType(dev)


def require_dev(dev, entry, donor):
    if not isinstance(entry, str) or not isinstance(donor, str) or dev.get(entry) != donor:
        raise PermissionError("No DEV_ONLY grant for this entry and world_key")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", nargs=2, metavar=("ENTRY", "WORLD_KEY"))
    args = parser.parse_args()
    panel = load_dev(report=not args.check)
    if args.check:
        require_dev(panel, *args.check)
        print("DEV_ONLY")
