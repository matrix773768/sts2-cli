"""Audit sealed OUTER-3 coverage using the same public mechanism tags as OUTER-2."""
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"engine/BuildValueScale"))
from bs_data import battle_records, train_rows
from bs_paths import OUT, open_pin, read, save, sha
from bs_reuse import fingerprint
from semantics import ALIASES, make_records

EXHAUST_SOURCES={"BurningPact","TrueGrit","SecondWind","Severance"}


@lru_cache(maxsize=4096)
def tags(name):
    return {word for rule in make_records(0,name,{})[0] for word in rule if isinstance(word,str)}


def summarize(labels):
    counts=defaultdict(Counter)
    worlds=defaultdict(lambda:defaultdict(set))
    builds=defaultdict(lambda:defaultdict(set))
    tagged_worlds=defaultdict(set)
    aliases=Counter()
    for row in labels:
        source=row["public"]
        cards={c["kind"] for c in source["deck"]}
        relics={ALIASES.get(r[0],r[0]) for r in source["relics"]}
        population=row["population"]
        flags=set().union(*(tags(c) for c in cards))
        counts[population]["all"]+=1
        aliases.update(c for c in cards if c in ALIASES)
        prefix=["exhaust"] if ("card_exhausted" in flags or "CharonsAshes" in relics) and (
            flags & {"exhaust_self","exhaust_other"} or cards & EXHAUST_SOURCES) else []
        if {"unblocked_hp_loss_own_turn","lose_hp"}<=flags:
            prefix.append("self_damage")
        for kind in prefix:
            counts[population][kind]+=1
            worlds[population][kind].add(row["seed"])
            builds[population][kind].add(fingerprint(source))
            if row.get("rare"):
                counts[population][kind+"_qualified_request"]+=1
            tagged_worlds[kind].add(row["seed"])
    return dict(counts=counts, aliases=aliases, worlds={a:{k:len(v) for k,v in b.items()} for a,b in worlds.items()},
                builds={a:{k:len(v) for k,v in b.items()} for a,b in builds.items()},
                tagged_worlds={k:len(v) for k,v in tagged_worlds.items()})


if __name__=="__main__":
    archive=read(OUT/"archive.json")
    assert sha(OUT/"external-index.json.gz")==archive["external_sha256"]
    assert open_pin(read(OUT/"confirmation-analysis.json")["raw"]).is_file()
    train=summarize(train_rows())
    confirm=summarize(r for r in battle_records(read(OUT/"battle-confirm.json")) if r["kind"]=="absolute")
    assert sum(p["all"] for p in train["counts"].values())==read(OUT/"training-freeze.json")["train_stats"]["rows"]
    save(OUT/"mechanism-alias-audit.json",dict(training_freeze=sha(OUT/"training-freeze.json"),
         confirmation=sha(OUT/"confirmation-analysis.json"), train=train, confirm=confirm))
    print("audited mechanism support",train["tagged_worlds"],confirm["tagged_worlds"],flush=True)
