"""Streaming reader for REP-9D.1. Uses only the Python standard library."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path

INDEX = Path(__file__).resolve().parents[2] / "experiments" / "m1-rep-9d1"


def load_json(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf8") as stream:
        return json.load(stream)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def index_digest(path):
    # Git normalizes text on checkout. Compressed asset checksums use literal bytes.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read_asset(root, entry, verify):
    path = root / entry["path"]
    if verify:
        digest = sha256(path)
        if digest != entry["sha256"]:
            raise ValueError(f"Wrong SHA-256 for {path}")
    return load_json(path)


def public_run(run, board, public_map):
    # At a C tap the latest Frame may still refer to the parent decision.
    # Native combat values at the tap take precedence over the run-side mirror.
    merged = dict(run, map=public_map)
    for key in ("hp", "max_hp", "gold", "potions", "potion_slots", "relics"):
        merged[key] = board[key]
    return merged


def unpack_attempt(group, prefix, r):
    s = group["spec"]
    p = group["pool"]
    boards = p["boards"]
    menus = p["menus"]
    public_map = prefix["map"]
    start = boards[r["start"]]
    run = p["context"][r["start_context"]]
    steps = []
    for step in r["path"]:
        board = boards[step["board"]]
        steps.append(dict(step, board=board, legal=menus[step["legal"]],
                          context=public_run(p["context"][step["context"]], board, public_map)))
    events = [dict(e, from_board=boards[e["from_board"]], to_board=boards[e["to_board"]],
                   origin="automatic_setup" if n==0 and s["kind"]=="C" else "action")
              for n,e in enumerate(r["events"])]
    final_board = boards[r["end"]]
    final_run = steps[-1]["context"] if steps else run
    return {
        "id": (s["source"], s["world"], r["arm"], r["rep"], r.get("game")),
        "partition": s["part"], "family": s["family"], "build": s["build"],
        "start": dict(kind=s["kind"], encounter=s["root"]["enc"], board=start, flags=r["start_flags"],
                      run=public_run(run, start, public_map), combat_prefix=prefix["combat_prefix"],
                      legal=menus[r["first_legal"]] if r["first_legal"] else None),
        "assignment": dict(policy=r["arm"], goal=r["goal"], actor_seed=r["actor_rng"],
                           pre_draw_commit=r["callback_lock"],
                           temperature=1.5 if r["arm"]=="B" else None, game_sample=r.get("game_seed"),
                           world_protocol="certified opening prior" if "game" in r else "paired fixed world"),
        "steps": steps, "events": events, "effects": r["effects"], "strict": r["strict"],
        "physical_route": r["physical_route"], "setup": r["setup"], "setup_payoff": r["setup_payoff"],
        "grid_observed": r["grid_met"], "alive": r["alive"], "early_win": r["early_win"],
        "end": dict(kind=r["boundary"], board=final_board, flags=r["end_flags"],
                    run=public_run(final_run, final_board, public_map) if r["boundary"]=="C" else None,
                    successor=r["successor"]), "continuation": None,
    }


def samples(partition, *, asset_root=None, index=INDEX, source=None, arm=None, verify=False):
    if partition not in ("learning", "validation"):
        raise ValueError("Unknown partition")
    index_path = Path(index) / (partition + "-index.json")
    if verify:
        declared = load_json(Path(index) / "data-index.json")["partitions"][partition]["sha256_lf"]
        if index_digest(index_path) != declared:
            raise ValueError(f"Wrong partition index digest for {partition}")
    manifest = load_json(index_path)
    root = Path(asset_root or os.environ.get("STS2_ASSET_ROOT") or
                Path(__file__).resolve().parents[3] / "sts2-assets") / manifest["asset_directory"]
    for entry in manifest["shards"]:
        if source is not None and source != entry["source"]:
            continue
        blob = read_asset(root, entry["data"], verify)
        if "prefix" in entry:
            prefixes = read_asset(root, entry["prefix"], verify)
            groups = blob["groups"]
        else:
            groups = [blob]
            prefixes = {str(blob["spec"]["world"]): blob["public_prefix"]}
        for group in groups:
            spec = group["spec"]
            prefix = prefixes[str(spec["world"])]
            if spec["part"] != partition or spec["anchor"] != prefix["anchor"]:
                raise ValueError("Shard and public prefix disagree")
            for r in group["attempts"]:
                if arm is None or arm == r["arm"]:
                    yield unpack_attempt(group, prefix, r)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("partition", choices=["learning", "validation"])
    cli.add_argument("--source", choices=["historical", "natural", "posterior"])
    cli.add_argument("--arm", choices=list("ABC"))
    cli.add_argument("--asset-root", type=Path)
    cli.add_argument("--index", type=Path, default=INDEX)
    cli.add_argument("--verify", action="store_true")
    args = cli.parse_args()
    count = sum(1 for _ in samples(**vars(args)))
    print(count)
