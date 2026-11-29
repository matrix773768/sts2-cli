"""Run the vertical acceptance paths. Raw public experience stays in a new local directory."""
from collections import Counter
from fractions import Fraction
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from batch import produce, experiences


def invoke(exe, mode, dest):
    proc = subprocess.run([str(exe), mode, str(dest), "1011"], check=True,
                          text=True, capture_output=True)
    return json.loads(proc.stdout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    exe, folder = args.executable.resolve(), args.output
    folder.mkdir(parents=True, exist_ok=False)
    run_file = folder / "run.jsonl"
    run = produce(exe, run_file, [1011, 1000, 1001, 1002])
    by_run, roots, ends = {}, {}, {}
    for row in experiences(run_file):
        kind = row["type"]
        if kind == "decision":
            rid = row["run"]
            obs = row["observation"]
            assert row["step"] == by_run.get(rid, 0)
            assert row["error"] is None
            assert 0 <= row["index"] < len(obs["menu"]) == len(row["evaluation"]["logits"]) == len(obs["rows"])
            by_run[rid] = row["step"] + 1
        if kind in ("battle_root", "battle_end"):
            counts = roots if kind == "battle_root" else ends
            counts[row["run"]] = counts.get(row["run"], 0) + 1
    for row in run["runs"]:
        rid = row["run"]
        assert by_run[rid] == row["steps"] and roots[rid] == ends[rid] == row["battles"]
    core = invoke(exe, "core", folder / "core.jsonl")
    with (folder / "core.jsonl").open(encoding="utf8") as stream:
        mass = 0
        unique = set()
        bag = None
        def descriptor(card):
            return json.dumps(card, sort_keys=True)
        for line in stream:
            row = json.loads(line)
            if row["type"] == "child" and row["c"] is not None:
                before = row["board"]
                assert not before["hand"] and not before["top"] and not before["bottom"]
                bag = Counter({descriptor(card): count for card, count in before["bag"]})
            if row["type"] == "C_successor":
                remaining = bag.copy()
                probability = Fraction(1)
                for card in row["board"]["hand"]:
                    key = descriptor(card)
                    probability *= Fraction(remaining[key], sum(remaining.values()))
                    remaining[key] -= 1
                after_bag = Counter({descriptor(c): n for c, n in row["board"]["bag"]})
                assert +remaining == after_bag
                assert abs(float(probability) - row["conditional_mass"]) < 1e-12
                mass += row["conditional_mass"]
                unique.add(json.dumps(row["board"], sort_keys=True))
                assert row["evaluation"]["logits"]
        assert abs(mass - 1) < 1e-10 and len(unique) == core["C_support"] == 500
    fork = invoke(exe, "fork", folder / "fork.json")
    bench = invoke(exe, "bench", folder / "bench.json")
    def digest(path):
        with path.open("rb") as source:
            return hashlib.sha256(source.read()).hexdigest()
    report = {"run": run, "core": core, "fork": fork, "benchmark": bench,
              "verified_draw_mass": mass, "unique_draw_successors": len(unique),
              "raw_files": {p.name: {"bytes": p.stat().st_size, "sha256": digest(p)}
                            for p in folder.iterdir()}}
    (folder / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
