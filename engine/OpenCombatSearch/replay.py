"""Re-execute retained options from the natural tape, including unselected and no-reference menus."""

from runner import *
import itertools


def audit(stage, split, n, arms, workers=6):
    started = time.time()
    base = {(j["seed"], len(j["prefix"])): j for j, _ in roots(split, n)}
    folders = [LOG / stage / a for a in arms]
    shards = sorted(folders[0].glob("*.json.gz"))
    dest = LOG / (stage + "-replay")

    def check(path):
        out = dest / path.name
        if out.exists():
            return read(out)["counts"]
        menus = {}
        todo = {}
        count = collections.Counter()
        for arm, folder in zip(arms, folders):
            for r in read(folder / path.name)["rows"]:
                root = (r["world"], r["entry_step"])
                tape = tuple(a[1] for a in r["actions"])
                for m in r["menus"]:
                    prefix = tape[: m["step"]]
                    key = (*root, prefix)
                    rec = menus.setdefault(key, {})
                    for i, o in enumerate(m.get("options", [])):
                        seq = tuple(o["actions"])
                        k = (*root, prefix + seq)
                        b = r["states"][o["state"]]
                        # Different query start positions may reach the same complete sequence.
                        endpoint = orjson.dumps(b)
                        if k in todo:
                            assert todo[k] == endpoint, (key, k)
                        todo[k] = endpoint
                        option = rec.setdefault(
                            seq, {"scores": {}, "chosen": {}, "arms": [], "end": b}
                        )
                        option["arms"].append(arm)
                        if "w" in m:
                            rec[seq]["scores"][arm] = m["w"][i]
                            rec[seq]["chosen"][arm] = i == m.get("chosen")
                        count["occurrences"] += 1
        results = {}
        keys = list(todo)
        for start in range(0, len(keys), 24):
            ks = keys[start : start + 24]
            jobs = [dict(base[k[:2]], open=True, force=k[2]) for k in ks]
            raw = native.simulate(jobs, None, exe=EXE)
            for k, w in zip(ks, raw):
                (f,) = w["settled"]
                seq = k[2]
                end = orjson.loads(todo[k])
                # A prefix can cross many earlier C; select the boundary on the last forced physical action.
                exact_tape = [a[1] for a in f["actions"][: len(seq)]] == list(seq)
                if end.get("terminal") is True:
                    ok = exact_tape and len(f["actions"]) == len(seq) and f["hp"] == end["hp"]
                    actual = dict(terminal=True, hp=f["hp"])
                else:
                    actual = next((b for s, b in f["cs"] if s == len(seq) - 1), None)
                    ok = exact_tape and actual == end
                if not ok:
                    write(
                        LOG / f"witness-{stage}-{k[0]}-{k[1]}-{len(seq)}.json.gz",
                        dict(job=jobs[ks.index(k)], expected=end, actual=actual, tape=exact_tape),
                    )
                    raise ValueError(f"C/terminal mismatch {k[0:2]}, depth {len(seq)}")
                results[k] = f["hp"]
        compact = []
        for (w, e, pref), rec in menus.items():
            if not rec:
                continue
            compact.append(
                dict(
                    world=w,
                    entry=e,
                    prefix=pref,
                    options=[dict(path=s, hp=results[w, e, pref + s], **v) for s, v in rec.items()],
                )
            )
        count.update(unique_replays=len(results), menus=len(compact))
        write(out, dict(rows=compact, counts=dict(count)))
        return count

    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        totals = collections.Counter()
        for counts in pool.map(check, shards):
            totals.update(counts)
    write(
        OUT / f"{stage}-replay.json",
        dict(
            counts=dict(totals), wall_seconds=time.time() - started, shards=len(shards), arms=arms
        ),
    )


if __name__ == "__main__":
    audit(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4])
