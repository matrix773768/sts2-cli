"""Audit every admitted candidate, including unchosen branches, by actual public-prefix replay."""

import os

os.environ["REP12_STRICT"] = "1"
from panel import *
from statistics_value import clustered


def main():
    bases = {(j["seed"], len(j["prefix"])): j for j, f in roots("confirm2", 512)}
    menus = {}
    for n in (4096, 262144):
        data = orjson.loads(gzip.decompress((LOG / f"live2-{n}.json.gz").read_bytes()))
        for block in data["blocks"]:
            for row in block["rows"]:
                key = (row["world"], row["entry_step"])
                tape = [a[1] for a in row["actions"]]
                for m in row["menus"]:
                    if m["count"] < 2:
                        continue
                    k = (*key, tuple(tape[: m["step"]]))
                    if k not in menus:
                        menus[k] = dict(options=m["options"], scores={})
                    assert menus[k]["options"] == m["options"]
                    menus[k]["scores"][n] = m["w"]
    todo = []
    for k, v in menus.items():
        j = bases[k[:2]]
        for i, opt in enumerate(v["options"]):
            todo.append((k, i, dict(j, prefix=j["prefix"] + list(k[2]), force=opt["actions"])))
        v["hp"] = [None] * len(v["options"])

    def replay(batch):
        records = simulate([j for _, _, j in batch], None, exe=SEARCH)
        for (k, i, j), raw in zip(batch, records):
            (f,) = raw["settled"]
            expected = menus[k]["options"][i]["end"]
            a = j["force"]
            assert [x[1] for x in f["actions"][: len(a)]] == a
            if expected.get("terminal") is True:
                assert len(f["actions"]) == len(a) and f["hp"] == expected["hp"]
            else:
                assert f["cs"][0] == [len(a) - 1, expected], (k, i)
            menus[k]["hp"][i] = f["hp"]

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        list(pool.map(replay, [todo[i : i + 16] for i in range(0, len(todo), 16)]))
    archive = []
    pairs = []
    oracle = []
    for (w, e, pr), m in menus.items():
        hp = m["hp"]
        assert all(h is not None for h in hp)
        archive.append(
            dict(
                world=w,
                entry_step=e,
                prefix=pr,
                plans=[o["actions"] for o in m["options"]],
                scores=m["scores"],
                settled_u5313=hp,
            )
        )
        if len(m["scores"]) != 2:
            continue
        small, big = m["scores"][4096], m["scores"][262144]
        outcomes = []
        for i in range(len(hp)):
            for j in range(i):
                if hp[i] == hp[j]:
                    continue
                delta = np.sign(hp[i] - hp[j])
                outcomes.append([(1 + np.sign(s[i] - s[j]) * delta) / 2 for s in (small, big)])
        if outcomes:
            pairs.append((w, *np.mean(outcomes, axis=0)))
        oracle.append((w, max(hp) - hp[int(np.argmax(small))], max(hp) - hp[int(np.argmax(big))]))
    dest = LOG / "all-candidate-continuations.json.gz"
    dest.write_bytes(gzip.compress(orjson.dumps(archive, option=orjson.OPT_NON_STR_KEYS), 1))
    p, s, b = zip(*pairs)
    w, rs, rb = zip(*oracle)
    value.save(
        OUT / "candidate-audit.json",
        dict(
            unique_menus=len(menus),
            candidate_replays=len(todo),
            all_native_C_or_terminal_exact=True,
            common=len(oracle),
            informative=len(pairs),
            small_rank_accuracy=np.mean(s),
            large_rank_accuracy=np.mean(b),
            paired_accuracy=clustered(p, np.array(b) - s),
            single_rollout_oracle_regret_small=np.mean(rs),
            single_rollout_oracle_regret_large=np.mean(rb),
            regret_change=clustered(w, np.array(rb) - rs),
            ledger=assets.entry(dest),
        ),
    )


if __name__ == "__main__":
    main()
