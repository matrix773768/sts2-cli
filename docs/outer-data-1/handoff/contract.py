"""OUTER-DATA-1 reference checks. Python 3.10+, standard library only."""
import unittest
from dataclasses import dataclass

TARGET = 32768
CUTS = (2048, 4096, 8192, 16384, TARGET)
OFF = (0, 0, 0)
UNKNOWN = (None, None, None)


@dataclass(frozen=True)
class Evidence:
    # Strict event order (not floor numbers). Use distinct ordinals within a step.
    clear1: int | None
    reach2: int | None
    clear2: int | None
    end: int
    status: str  # death / win / unresolved

    def __post_init__(self):
        events = (self.clear1, self.reach2, self.clear2)
        if self.status not in ("death", "win", "unresolved"):
            raise ValueError("unknown status")
        if type(self.end) is not int or self.end < 0:
            raise ValueError("invalid end ordinal")
        previous = -1
        missing = False
        for t in events:
            if t is None:
                missing = True
            elif missing or type(t) is not int or not previous < t <= self.end:
                raise ValueError("invalid milestone order")
            else:
                previous = t
        if (self.status == "win") != (self.clear2 is not None):
            raise ValueError("inconsistent terminal evidence")

    def ledger(self):
        absent = 0 if self.status == "death" else None
        return tuple(1 if t is not None else absent
                     for t in (self.clear1, self.reach2, self.clear2))

    def supervision(self, at, *, actual):
        # Call only after verifying the source, projection and eligibility.
        if type(at) is not int or not 0 <= at < self.end or type(actual) is not bool:
            raise ValueError("expected a nonterminal row and explicit actual flag")
        if not actual or self.status == "unresolved":
            return UNKNOWN, OFF
        mask = tuple(int(t is None or at < t)
                     for t in (self.clear1, self.reach2, self.clear2))
        return self.ledger(), mask


def slots(qualified, inflight, batch=128):
    """Use one writer and an atomic reservation. Include pending reads in inflight."""
    if any(type(x) is not int or x < 0 for x in (qualified, inflight, batch)):
        raise ValueError("invalid counter")
    if qualified + inflight > TARGET or batch == 0:
        raise ValueError("invalid quota or batch")
    return min(batch, TARGET - qualified - inflight)


class Checks(unittest.TestCase):
    def test_four_endings(self):
        for n in range(4):
            events = [10, 20, 30][:n] + [None] * (3 - n)
            item = Evidence(*events, 40, "win" if n == 3 else "death")
            self.assertEqual(item.supervision(0, actual=True),
                             ((1,) * n + (0,) * (3 - n), (1, 1, 1)))

    def test_transition(self):
        item = Evidence(10, 20, None, 40, "death")
        self.assertEqual(item.supervision(10, actual=True), ((1, 1, 0), (0, 1, 1)))
        self.assertEqual(item.supervision(20, actual=True)[1], (0, 0, 1))

    def test_not_taken(self):
        item = Evidence(10, 20, 30, 30, "win")
        self.assertEqual(item.supervision(2, actual=False), (UNKNOWN, OFF))

    def test_prefix(self):
        item = Evidence(10, None, None, 20, "unresolved")
        self.assertEqual(item.ledger(), (1, None, None))
        self.assertEqual(item.supervision(2, actual=True), (UNKNOWN, OFF))

    def test_bad_evidence(self):
        for row in [(None, 9, None, 10, "death"), (2, 1, 4, 5, "win"),
                    (1, 2, None, 3, "win"), (1, 2, 3, 4, "death")]:
            with self.assertRaises(ValueError):
                Evidence(*row)

    def test_end(self):
        with self.assertRaises(ValueError):
            Evidence(None, None, None, 4, "death").supervision(4, actual=True)

    def test_stop(self):
        self.assertEqual(slots(TARGET, 0), 0)
        self.assertEqual(slots(TARGET - 8, 5), 3)
        self.assertEqual(slots(8192, 0), 128)
        with self.assertRaises(ValueError):
            slots(TARGET, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
