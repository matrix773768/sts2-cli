"""Independently compare persisted public C rows with the original live B40 encoder."""
from argparse import ArgumentParser
from collections import defaultdict
from time import perf_counter

import numpy as np
import torch

from act2_adapt_job import POLICY, ROOT, open_pin, output, pin, read, save
from act2_c_inventory import ZONES, partition
from act2_play import p
from encode import token
from exact_score import PublicRows


def expand(board, cards):
    v = dict(board)
    for zone in ZONES:
        v[zone] = [cards[i] for i in board[zone]]
    v["bag"] = [[cards[i],n] for i,n in board["bag"]]
    return v


def check(part, score):
    public = read(open_pin(part["public"]))
    source = read(open_pin(part["source"]))
    native = {r["seed"]: r["arms"] for r in source}
    packed = np.load(open_pin(part["tensors"]))
    table, ptr, values, meta = [packed[k] for k in ("table","ptr","values","meta")]
    assert len(meta) == part["C"]
    tasks = []
    cache = PublicRows()
    for i,f in enumerate(public["fights"]):
        if not f["valid"]:
            assert f["y"] is None
            continue
        original_arm = native[f["seed"]][f["arm"]]
        assert original_arm["verified"] and original_arm["proof"]["actual"]
        world = original_arm["world"]
        src = next(r for r in world["settled"] if r["entry_step"] == f["entry_step"])
        assert src["hp"] == f["y"] and f["split"] == partition(f["seed"])
        assert src["before"] == f["before"] and src["after"] == f["after"]
        deck = [public["cards"][d] for d in f["deck"]]
        assert deck == [world["cards"][j] for j in src["deck"]]
        ids = np.flatnonzero(meta[:,2]==i)
        proofs = dict(src["cs"])
        for j,(_, valid, compact) in zip(ids, [r for r in f["points"] if r[1]], strict=True):
            seed, is_dev, _, tier, h, y, groups, step = meta[j]
            assert valid and is_dev == (f["split"]=="dev") and seed==f["seed"]
            b = expand(compact, public["cards"])
            assert b == proofs[step] and h == b["hp"] and y == src["hp"]
            assert b["terminal"] is None and b["phase"] == "PlayerTurnStart" and len(b["enemies"])+1==groups
            live = cache.encode(b,[cache.card(c) for c in deck],p.orjson.dumps(deck))
            indices=values[ptr[j]:ptr[j+1]]
            assert np.array_equal(np.asarray(cache.table,dtype=np.float32)[live],table[indices])
            tasks.append((b,deck,indices,groups))
    for b,deck,indices,groups in tasks[::max(1,len(tasks)//20)]:
        expected, = score.values([b],deck)
        with torch.inference_mode():
            from_disk, = score.model(torch.from_numpy(table),torch.from_numpy(indices[None]),int(groups)).tolist()
        assert b["hp"]-from_disk==expected
    return dict(shard=part["part"], matched=len(tasks), exact_score_comparisons=len(tasks[::max(1,len(tasks)//20)]))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("inventory")
    cli=parser.parse_args()
    begin=perf_counter()
    torch.set_num_threads(1)
    path=ROOT/cli.inventory/"result.json"
    index=read(path)
    policy=read(POLICY)
    state=torch.load(open_pin(policy["b40"]),map_location="cpu",weights_only=True)
    scorer=p.value()
    scorer.model.load_state_dict(state["weights"],strict=True)
    parts=index["parts"]
    sample=[check(parts[i],scorer) for i in (0,len(parts)//2,len(parts)-1)]
    groups=defaultdict(set)
    for label in ("enemy","enemy_power","player_power","card"):
        for key in index["coverage"]:
            namespace,_,name=key.partition("/")
            if namespace==label:
                groups[token(name)].add(name)
    conflicts={str(k): sorted(names) for k,names in groups.items() if len(names)>1}
    save(output()/"result.json",dict(inventory=pin(path), scorer=policy["b40"], checks=sample,
        observed_name_hash_collision=conflicts, named_tokens=len(groups), seconds=perf_counter()-begin,
        audit="independent live encoder and exact public array parity on three predetermined shards"))


if __name__=="__main__":
    main()
