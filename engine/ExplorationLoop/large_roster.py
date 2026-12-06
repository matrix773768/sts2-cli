"""Allocate only unused, independently replayed natural entrance worlds."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from large_paths import FRESH_CAP, FRESH_START, LEARN, LOOP0, LOOP1, OUT, RAW, ROOMS, open_pin, pin, read, save, sha
from search_census import rank
from shared_paths import HARD


def quotas(size):
    ordinary = round(size * .20)
    elite = (size - ordinary) // 2
    return dict(Ordinary=ordinary, Elite=elite, Boss=size-ordinary-elite)


def excluded_worlds():
    files = [*sorted(LOOP1.glob("*-plan.json")), LOOP0 / "formal-plan.json", LOOP0 / "pilot-plan.json"]
    taken = set()
    fingerprints = {}
    for path in files:
        ledger = read(path)
        fingerprints[path.relative_to(LOOP1.parent).as_posix()] = sha(path)
        for v in ledger.get("entries", []) + ledger.get("roots", []):
            seed = v.get("seed", v.get("job", {}).get("seed"))
            if seed is not None:
                taken.add(seed)
    opened = {e["job"]["seed"] for name in ("panel.json", "natural-panel.json")
              for entries in read(HARD / name)["panels"].values() for e in entries}
    return taken, opened, fingerprints


def fresh_entries(ref):
    data = read(open_pin(ref))
    for index, (world, proof) in enumerate(zip(data["worlds"], data["proof"], strict=True)):
        seed = world["world"]
        assert seed == proof["world"] and FRESH_START <= seed < FRESH_START + FRESH_CAP
        by_room = {}
        for j, f in enumerate(world["settled"]):
            room = f["room"] if f["room"] in ("Elite", "Boss") else "Ordinary"
            entry = dict(seed=seed, offset=f["entry_step"], room=room, source=ref,
                         world_index=index, fight_index=j, origin="fresh")
            priority = rank("loop1-entry-within-world", seed, room, entry["offset"])
            if room not in by_room or priority < by_room[room][0]:
                by_room[room] = priority, entry
        yield from (v[1] for v in by_room.values())


class Roster:
    def __init__(self):
        self.explored, self.opened, self.fingerprints = excluded_worlds()
        self.rows = {room: [] for room in ROOMS}
        self.source_refs = []
        self.fresh_count = 0
        catalog = read(LOOP1 / "source-catalog.json")["asset"]
        old = read(open_pin(catalog))
        for room, entries in old.items():
            self.rows[room] = [e for e in entries if e["origin"] == "archived"
                               and e["seed"] not in self.explored and e["seed"] not in self.opened]
            assert all(4294920000 <= e["seed"] < 4294936000 for e in self.rows[room])
        self.old_counts = {room: len(v) for room, v in self.rows.items()}
        self.old_worlds = len({r["seed"] for q in self.rows.values() for r in q})
        self.catalog = catalog
        self.refresh()

    def refresh(self):
        file = OUT / "fresh-source.json"
        source = read(file) if file.exists() else {"sources": [], "worlds": 0}
        pins = source["sources"]
        assert pins[:len(self.source_refs)] == self.source_refs
        with ThreadPoolExecutor(8) as workers:
            for entries in workers.map(lambda r: list(fresh_entries(r)), pins[len(self.source_refs):]):
                for entry in entries:
                    assert entry["seed"] not in self.explored and entry["seed"] not in self.opened
                    self.rows[entry["room"]].append(entry)
        self.source_refs = pins
        self.fresh_count = source["worlds"]
        for room, entries in self.rows.items():
            entries.sort(key=lambda e: (e["origin"] != "archived",
                                        rank("loop2-large-entrance", room, e["seed"], e["offset"])))
        save(OUT / "entrance-audit.json", dict(
            archived=self.catalog, archived_counts=self.old_counts, archived_worlds=self.old_worlds,
            prior_loop_used=len(self.explored), open_dev_worlds=len(self.opened),
            exclusion_ledgers=self.fingerprints, old_training_source=sha(LEARN / "train-source-progress.json"),
            fresh_worlds=self.fresh_count, by_room={r: Counter(e["origin"] for e in v) for r, v in self.rows.items()},
            known_worlds=len({r["seed"] for q in self.rows.values() for r in q})))

    def available(self, used):
        return {room: sum(e["seed"] not in used for e in rows) for room, rows in self.rows.items()}

    def take(self, requested, used, generation, wave):
        slate = []
        reserved = set(used)
        for room in ("Boss", "Elite", "Ordinary"):
            want = requested.get(room, 0)
            if want <= 0:
                continue
            for e in self.rows[room]:
                if e["seed"] in reserved:
                    continue
                slate.append(e)
                reserved.add(e["seed"])
                want -= 1
                if not want:
                    break
        return sorted(slate, key=lambda e: rank("loop2-large-slate", generation, wave, e["seed"], e["offset"]))
