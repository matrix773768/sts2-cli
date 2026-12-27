"""Reference public observation delta. Exact ordered values never depend on an embedding."""

from dataclasses import dataclass

FIELDS = frozenset(
    "bag block bottom choice discard enemies energy exhaust gold hand hp max_energy max_hp phase play potion_slots potions powers relics round stars terminal top turn".split()
)


@dataclass(frozen=True)
class Change:
    key: str
    before: object
    after: object


@dataclass(frozen=True)
class PublicDelta:
    """Sparse field replacement for already-public C boards. Treat payload values as immutable."""

    updates: tuple

    @classmethod
    def between(cls, a, b):
        if set(a) != FIELDS or set(b) != FIELDS:
            raise ValueError("expected a full public board")
        return cls(tuple(Change(k, a[k], b[k]) for k in sorted(FIELDS) if a[k] != b[k]))

    def apply(self, state, reverse=False):
        out = state.copy()
        for d in self.updates:
            prev, new = (d.after, d.before) if reverse else (d.before, d.after)
            if out[d.key] != prev:
                raise ValueError("public field changed since this delta was created")
            out[d.key] = new
        return out
