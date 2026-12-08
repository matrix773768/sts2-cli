"""Freeze public-only root selection, candidate retention, and independent seed namespaces."""
from collections import defaultdict
from hashlib import blake2b
from itertools import zip_longest

from chance_paths import OUT, SEARCH, open_pin, read, save, sha
from search_census import root as census_root

DOSES = (2, 4, 8, 16, 32)
DRAWS = 16
ROOMS = ("Ordinary", "Elite", "Boss")
FRESH = (4018100000, 512)
ONLINE = (4018200000, 2048)
DEV_ROOM_TARGETS = {"Ordinary": 32, "Elite": 48, "Boss": 48}
INDEPENDENT_ROOM_TARGETS = {"Ordinary": 64, "Elite": 96, "Boss": 96}


def rank(*args):
    return blake2b(repr(args).encode(), person=b"REP18_CHANCE0", digest_size=16).digest()


def sample(root, fold, index):
    return int.from_bytes(rank("conditional-sample", root["id"], fold, index)[:8], "little") >> 1


def room(job):
    return job["room"] if job["room"] in ("Elite", "Boss") else "Ordinary"


def is_b(row):
    return (not row["has_reference"] and row["count"] >= 2 and
            row["stats"]["reference_stop"] in ("unknown_draw", "mechanism_rng"))


def interleave(arms):
    return [root for seat in zip_longest(*arms) for root in seat if root is not None]


def public_pool(fights, panel, targets):
    eligible = defaultdict(list)
    representative = []
    for f in fights:
        if not f.get("rows"):
            continue
        j = f["job"]
        ident = (j["seed"], len(j["prefix"]))
        public = min(f["rows"], key=lambda q: rank(panel, "one-query-per-fight", ident, q["step"]))
        representative.append(census_root(f, public, panel, "representative"))
        for row in f["rows"]:
            if is_b(row):
                event = row["reference_barrier"]
                bucket = (event["event"], event["binding"]["kind"], bool(event["prefix"]))
                eligible[room(j)].append((bucket, f, row))
    chosen = {}
    for label in ROOMS:
        strata = defaultdict(list)
        for bucket, f, row in sorted(eligible[label], key=lambda item: rank(
                panel, "B-root", label, item[1]["job"]["seed"], len(item[1]["job"]["prefix"]), item[2]["step"])):
            strata[bucket].append((f, row))
        ordered = interleave([strata[k] for k in sorted(strata)])
        by_world = set()
        chosen[label] = []
        for f, row in ordered:
            seed = f["job"]["seed"]
            if seed in by_world:
                continue
            by_world.add(seed)
            chosen[label].append(census_root(f, row, panel, "B"))
            if len(chosen[label]) == targets[label]:
                break
    representative.sort(key=lambda r: rank(panel, "rep-root", r["id"]))
    return interleave([chosen[k] for k in ROOMS]), representative


def development():
    file = OUT / "development-plan.json.gz"
    if file.exists():
        return read(file)
    source = SEARCH / "census.json"
    refs = read(source)["files"]
    fights = (f for ref in refs for f in read(open_pin(ref)) if "failure" not in f)
    roots, rep = public_pool(fights, "Dev", DEV_ROOM_TARGETS)
    rep = rep[:120]
    assert not {r["job"]["seed"] for r in roots} & set(range(FRESH[0], sum(FRESH)))
    plan = dict(source=sha(source), roots=roots, representative=rep)
    save(file, plan)
    return plan


def retain(menu):
    """Take all physical menu records; force and label only the frozen representative subset."""
    opts, values = menu["options"], menu["scores"]
    possible = [i for i, option in enumerate(opts) if not option["end"].get("terminal") or option["end"]["hp"] > 0]
    order = sorted(possible or range(len(opts)), key=lambda i: (-values[i], i))
    top = order[0]
    near = order[1] if len(order) > 1 else next(i for i in range(len(opts)) if i != top)

    def signature(end):
        return (end.get("terminal", False), end.get("hp"), end.get("energy"),
                repr(end.get("powers")), repr(end.get("enemies")), repr(end.get("potion_slots")))

    remaining = [i for i in order if i not in (top, near)]
    diverse = next((i for i in remaining if opts[i]["actions"][0] not in
                    {opts[top]["actions"][0], opts[near]["actions"][0]} and
                    signature(opts[i]["end"]) != signature(opts[top]["end"])), None)
    selected = [(top, "J-B-best"), (near, "near-score")] + ([] if diverse is None else [(diverse, "different-first-action-and-end")])
    rows = [dict(id="F", path=[menu["actor"]], role="physical-actor-once")]
    for ordinal, reason in selected:
        rows.append(dict(id=f"D{ordinal}", path=opts[ordinal]["actions"], end=opts[ordinal]["end"],
                         score=values[ordinal], role=reason, menu_index=ordinal,
                         eligible=ordinal in possible))
    return rows
