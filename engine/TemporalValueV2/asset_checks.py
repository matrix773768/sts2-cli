"""Read small stratified samples of frozen experience and time matched real menus."""
from collections import Counter, defaultdict
from hashlib import sha256
from time import perf_counter_ns

import numpy as np
import orjson
import torch

from revision_paths import PRODUCTION, V1_OUT, pinned, read, sha
from condition_features import EVENTS, FIELDS
from public_v2 import PublicEncoder
from temporal_scoring import TemporalScorer as V1Scorer, initialized as initialized_v1


def positions(items, limit):
    if len(items) <= limit:
        return items
    return [items[i * (len(items) - 1) // (limit - 1)] for i in range(limit)]


def production_sample():
    """Read only frozen admitted root, natural C, and branch later C tables."""
    index_path = PRODUCTION / "shard-index.json.gz"
    archive = read(PRODUCTION / "archive.json")
    assert sha(index_path) == archive["files"][index_path.name]
    data = read(index_path)
    assert data["identity"] == archive["state"]
    refs = defaultdict(list)
    for item in data["shards"]:
        if item["admit"]:
            refs[item["origin"]].append(item)
    sample, seen = [], Counter()
    bins = Counter()
    checked_receipts = 0
    for origin, receipts in refs.items():
        for ref in positions(receipts, 84 if origin == "12J" else 11):
            shard = read(pinned(ref))
            assert shard["identity"] == data["identity"] and shard["origin"] == origin
            roots = read(pinned(shard["proofs"]["pairs"]))["rows"]
            entries = {x["id"]:x for x in read(pinned(shard["proofs"]["natural"]))["rows"] if "id" in x}
            branches = None
            checked_receipts += 1
            for i in positions(ref["admit"], min(7,len(ref["admit"]))):
                g = roots[i]
                cell = (g["room"], g["enc"], g["split"], origin.split(":")[0])
                if seen[cell] >= 4:
                    continue
                seen[cell] += 1
                e = entries[g["natural"]]
                assert e["split"] == g["split"] and len(g["choices"]) == 4
                old, *alternatives = g["choices"]
                if "legacy" in e:
                    old_ref = e["legacy"]
                    natural = read(pinned(old_ref["shard"]))["records"][old_ref["row"]]
                else:
                    natural = e["natural"]
                assert natural["C"][old["C_index"]][1] == old["C"]
                sample.append((cell, "deployed-natural-C", old["C"], e["deck"]))
                for alt in alternatives:
                    sample.append((cell, "alternative-start-C", alt["C"], e["deck"]))
                if branches is None:
                    branches = {r["id"]:r for r in read(pinned(shard["proofs"]["branches"]))["rows"]}
                alt = alternatives[seen[cell] % len(alternatives)]
                later = branches[alt["record"]]["later_C"]
                if later:
                    sample.append((cell, "branch-later-C", later[len(later)//2][1], e["deck"]))
    assert {c[0] for c, _, _, _ in sample} == {"Elite","Boss"}
    assert {"train","holdout"} <= {c[2] for c, _, _, _ in sample}
    assert {"12J","new"} == {c[3] for c, _, _, _ in sample}
    assert len({c[1] for c, _, _, _ in sample}) == 12
    encoder = PublicEncoder()
    by_event, valid, unknown, roles, sides = (Counter() for _ in range(5))
    for at in range(0,len(sample),32):
        rows = sample[at:at+32]
        batch = encoder.prepare_pairs([b for _, _, b, _ in rows], [d for _, _, _, d in rows])
        for i, (cell, role, board, _) in enumerate(rows):
            r = batch.features[i]
            roles[role] += 1
            sides[cell[0]] += 1
            bins["/".join(cell)] += 1
            assert torch.equal(batch.batch.conditions[i,:len(board["enemies"])], torch.from_numpy(r.conditions))
            assert not batch.batch.conditions[i,len(board["enemies"]):].any()
            for j, name in enumerate(EVENTS):
                for cond, enemy in zip(r.conditions[:,j], board["enemies"], strict=True):
                    by_event[name] += int(cond[FIELDS.index("present")])
                    valid[name] += int(cond[FIELDS.index("rule_valid")])
                    unknown[name] += int(cond[FIELDS.index("present")] and not cond[FIELDS.index("eligible_known")])
                    if enemy["hp"] <= 0:
                        assert not cond.any()
    return dict(index=sha(index_path), receipts=checked_receipts, groups=sum(seen.values()), C=len(sample),
                strata=bins, roles=roles, rooms=sides, present=by_event, supported=valid,
                eligibility_unknown=unknown)


def timed(variants, repeats=17):
    samples = {k:[] for k in variants}
    items = tuple(variants.items())
    for repeat in range(-3,repeats):
        for name, fn in items if repeat % 2 == 0 else reversed(items):
            t = perf_counter_ns()
            fn()
            if repeat >= 0:
                samples[name].append((perf_counter_ns() - t)/1000)
    return {k:dict(p50_us=float(np.median(v)), p95_us=float(np.quantile(v,.95)),
                   repeats=len(v)) for k,v in samples.items()}


@torch.inference_mode()
def measure(lane, t0, t1):
    assets = read(V1_OUT/"archive.json")["assets"]
    pin = next(a for a in assets if a["path"].endswith("/dev-timing-menus.json.gz"))
    menus = read(pinned(pin))
    refs = [q for q in menus if any(not o["end"].get("terminal") for o in q["c_menu"])]
    def count(query):
        return sum(not row["end"].get("terminal") for row in query["c_menu"])
    def slots(query):
        return max((len(row["end"].get("enemies", ())) for row in query["c_menu"]),default=0)
    widest = max(refs,key=count)
    nonterminal = [o for o in widest["c_menu"] if not o["end"].get("terminal")]
    cases = {f"candidate-{n}":dict(c_menu=nonterminal[:n], deck=widest["deck"]) for n in (1,8,32)}
    cases.update({f"native-{n}":min(refs,key=lambda q:abs(count(q)-n)) for n in (20,40)})
    cases["native-multi"] = min((q for q in refs if slots(q)>=3),key=lambda q:abs(count(q)-20))
    from value_v2 import TemporalScorer
    scorers = {f"v1-{a}": V1Scorer(initialized_v1(a,lane.sc.model)) for a in ("T0","T1")}
    scorers.update({"v2-T0":TemporalScorer(t0), "v2-T1":TemporalScorer(t1)})
    outcomes = {}
    for key,q in cases.items():
        boards = [x["end"] for x in q["c_menu"]]
        v1 = scorers["v1-T0"].encoder
        v2 = scorers["v2-T0"].encoder
        old, new = v1.prepare(boards,q["deck"]).batch, v2.prepare(boards,q["deck"]).batch
        lane.clock = Counter()
        full = dict(old=lambda:lane.score(q))
        full.update({a:(lambda sc=sc:sc.score(q)) for a,sc in scorers.items()})
        forward = dict(old=lambda:lane.sc.model(old.table,old.indices,old.groups))
        forward.update({a:(lambda sc=sc, b=old if a.startswith("v1-") else new:sc.model(b))
                        for a,sc in scorers.items()})
        encode = {"v1":lambda:v1.prepare(boards,q["deck"]), "v2":lambda:v2.prepare(boards,q["deck"])}
        cond = []
        for _ in range(17):
            stats = Counter()
            v2.prepare(boards,q["deck"],stats)
            cond.append(stats["condition_pack_ns"]/1000)
        outcomes[key] = dict(candidates=len(boards), live_C=count(q), enemy_slots=slots(q),
                             condition_bytes=new.conditions.numel()*new.conditions.element_size(),
                             encode=timed(encode), forward=timed(forward), full_score=timed(full),
                             condition_pack_us=dict(p50=float(np.median(cond)),p95=float(np.quantile(cond,.95))),
                             menu_sha256=sha256(orjson.dumps(q,option=orjson.OPT_SORT_KEYS)).hexdigest())
    return dict(source=pin, source_menus=len(menus), shapes=outcomes, torch=torch.__version__,
                threads=torch.get_num_threads())
