"""Finite-bag encounter marginals from completed, observable fights only."""

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import groupby


class Pools:
    def __init__(self, table, tags):
        self.tags = {enemy: frozenset(values) for enemy, values in tags.items()}
        self.names = {
            key[:-1]: {kind: tuple(sorted(law)) for kind, law in panel["laws"].items()}
            for key, panel in table.items() if key.endswith("1")
        }
        self.sequence = lru_cache(maxsize=1024)(self._sequence)

    def _sequence(self, region, kind, past, next_weak=0):
        names = self.names[region][kind]
        previous = tuple(enemy for enemy in past if enemy in names)
        consumed = len(previous) % len(names)
        used = set(previous[-consumed:]) if consumed else set()
        last = past[-1] if past else ""
        if len(used) != consumed:
            raise ValueError("repeated encounter in the observed bag")

        # Only names with the same tags and observed history are exchangeable.
        def group(enemy):
            return tuple(sorted(self.tags[enemy])), enemy in used, enemy == last

        classes = [tuple(v) for _, v in groupby(sorted(names, key=group), key=group)]
        full = tuple(map(len, classes))
        initial = tuple(0 if c[0] in used else len(c) for c in classes)
        prior = {last: 1.0}
        if next_weak:
            prior = dict(self.sequence(region, "Weak", past)[next_weak - 1])
        states = {(initial, e): p for e, p in prior.items()}
        out = []
        for _ in range(3 if kind == "Weak" else 16):
            totals = Counter()
            after = defaultdict(float)
            for (bag, prev), weight in states.items():
                if not any(bag):
                    bag = full
                tags = self.tags.get(prev, ())
                eligible = [
                    0 if self.tags[c[0]].intersection(tags) else count - int(prev in c and count == len(c))
                    for c, count in zip(classes, bag)
                ]
                if not sum(eligible):
                    eligible = list(bag)
                unit = weight / sum(eligible)
                for j, count in enumerate(eligible):
                    if count:
                        rest = bag[:j] + (bag[j] - 1,) + bag[j+1:]
                        after[rest, classes[j][0]] += unit * count
                        totals[j] += unit * count
            dist = tuple(sorted((e, w / len(classes[j])) for j, w in totals.items() for e in classes[j]))
            if abs(sum(p for _, p in dist) - 1.) > 1e-10:
                raise ArithmeticError("encounter mass")
            out.append(dist)
            states = after
        return out

    def mixture(self, public, seen):
        second = public["act"] == 2
        region = "Hive" if second else public["region"]
        seen = [(kind, e) for floor, kind, e in seen if (floor > 16) == second]
        weak = tuple(e for kind, e in seen if kind == "Weak")
        monsters = tuple(e for kind, e in seen if kind in ("Weak", "Normal"))
        elites = tuple(e for kind, e in seen if kind == "Elite")
        if len(monsters) != public["monster_visits"] or len(elites) != public["elite_visits"]:
            raise ValueError("inconsistent public encounter history")
        left = max(0, (2 if second else 3) - len(monsters))
        return {
            "Weak": self.sequence(region, "Weak", weak)[:left] if left else [],
            "Normal": self.sequence(region, "Normal", monsters, left),
            "Elite": self.sequence(region, "Elite", elites),
        }
