"""Optional historical check. No game results are used. Python 3 standard library."""
import argparse
import csv
import gzip
import json
import math
import re
from collections import defaultdict
from statistics import median

TARGETS = {"RuptureCard", "InfernoCard"}


def read_menus(path):
    records = {}
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as fp:
        for row in csv.DictReader(fp):
            if row["source"] != "standard" or row["room"] not in {"Monster", "Elite"}:
                continue
            if row["ench"] != "[[],[],[]]":
                continue
            key = row["id"], row["choice"]
            cards = tuple(tuple(c) for c in json.loads(row["faces"]))
            scores = json.loads(row["scores"])
            pick = 3 if "None" in row["action"] else int(re.search(r"Some\((\d)", row["action"])[1])
            if len(cards) != 3 or len(scores) != 4 or not all(0 < s < 1 for s in scores):
                raise ValueError(("Unexpected score layout", key))
            if pick != scores.index(max(scores)) or (pick != 3 and cards[pick][0] != row["chosen"]):
                raise ValueError(("Decision mismatch", key))
            logit = [math.log(s / (1 - s)) for s in scores]
            record = (int(key[0], 16) % 5, row["act"], cards,
                      tuple(v - logit[-1] for v in logit), pick)
            if records.setdefault(key, record) != record:
                raise ValueError(("Conflicting duplicates", key))
    return records


def check(records, use_act):
    hits = n = pair_hits = pairs = missing = 0
    for fold in range(5):
        train = defaultdict(list)
        for group, act, cards, delta, _ in records.values():
            if group == fold:
                continue
            for card, v in zip(cards, delta):
                train[card].append(v)
                if use_act:
                    train[(act,) + card].append(v)
        table = {key: median(values) for key, values in train.items()}
        for group, act, cards, delta, pick in records.values():
            if group != fold:
                continue
            pred = []
            for card in cards:
                missing += card not in table
                key = (act,) + card if use_act else card
                pred.append(table.get(key, table.get(card, 0.0)))
            pred.append(0.0)
            hits += pred.index(max(pred)) == pick
            n += 1
            keep = [i for i, card in enumerate(cards) if card[0] not in TARGETS]
            if len(keep) == 2:
                j, k = keep
                if delta[j] != delta[k] and pred[j] != pred[k]:
                    pairs += 1
                    pair_hits += (delta[j] - delta[k]) * (pred[j] - pred[k]) > 0
    if not n or not pairs:
        raise ValueError("Insufficient input coverage")
    print("use_act", use_act, "fallback_zero", missing,
          "choice", hits, n, f"{hits/n:.2%}", "pair", pair_hits, pairs, f"{pair_hits/pairs:.2%}")
    return hits, n, pair_hits, pairs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("offers")
    data = read_menus(parser.parse_args().offers)
    worlds = len({key[0] for key in data})
    print("worlds", worlds, "menus", len(data))
    got = (worlds, check(data, False), check(data, True))
    expected = (24017, (22689, 31243, 26902, 30928), (24983, 31243, 27717, 30928))
    if got != expected:
        raise SystemExit("Historical counts differ. Check source and fields before interpreting.")
