"""Recalculate estimates from path-level results, with clusters at the original donor."""

from study import *
import io


def load(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def table(path, rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                k: round(float(v), 8) if isinstance(v, (float, np.floating)) else v
                for k, v in row.items()
            }
        )
    write(path, buf.getvalue().encode())


def interval(rows, key, owner):
    rng = np.random.default_rng(676333)
    groups = collections.defaultdict(list)
    for r in rows:
        groups[r[owner]].append(float(r[key]))
    a = np.array([(sum(x), len(x)) for x in groups.values()])
    s = a.sum(0)
    b = np.concatenate([a[rng.integers(0, len(a), (250, len(a)))].sum(1) for _ in range(40)])
    return [float(s[0] / s[1]), *np.quantile(b[:, 0] / b[:, 1], [0.025, 0.975]).tolist()]


def teacher(d, double=False):
    c = d / ("boards64" if double else "boards2")
    info = read(c / "checked.json")
    selected = read(d / "frozen.json")["pick"]["C"]
    rows = list(csv.DictReader((c / "records.csv").open()))
    paired = [x for x in rows if int(x["pair_n"]) > 0]
    results = []
    for arm, b in info["arms"].items():
        data = np.loadtxt(c / f"{arm}.ns").sum(0)
        _, count, entities, changes, coldrows, cold, full, diff, inc, update = data
        results.append(
            dict(
                arm=arm,
                primary=int(arm == selected),
                **b["metrics"],
                native_gap=b["parity"][0],
                delta_gap=b["incremental_max"],
                negative=b["negative"],
                resource_regret=b["resource"]["regret"],
                rows=entities / count,
                changes=changes / count,
                coldrows=coldrows / count,
                cold_us=cold / count / 1e3,
                full_us=full / count / 1e3,
                diff_us=diff / count / 1e3,
                inc_us=inc / count / 1e3,
                update_us=update / count / 1e3,
            )
        )
    table(DOC / ("DISTILL64.csv" if double else "DISTILL.csv"), results)
    table(DOC / ("C-ROOTS64.csv" if double else "C-ROOTS.csv"), rows)
    stats = {}
    for k, v in [
        ("all", paired),
        ("FIX", [x for x in paired if x["source"] == "FIX"]),
        ("loop", [x for x in paired if x["source"] != "FIX"]),
    ]:
        stats[k] = dict(
            n=len(v),
            gain=interval(v, "gain", "owner"),
            changed=sum(int(x["changed"]) for x in v),
            wins=sum(float(x["gain"]) > 0 for x in v),
            losses=sum(float(x["gain"]) < 0 for x in v),
        )
    return dict(
        paired=stats,
        roots=len(rows),
        unique=info["unique"],
        rows=info["n"],
        negative=info["negative"],
        over1=sum(float(x["regret"]) > 1 for x in rows),
        clipped=sum(x["clipped"] != x["chosen"] for x in rows),
        clipped_regret=interval(rows, "clipped_regret", "owner"),
        regret=interval(rows, "regret", "owner"),
        facts=info["facts"],
        dedup=info["dedup"],
        refmax=info["reference_max"],
    )


def comparisons(d):
    bypath, quality, root, proposal, proof = [], [], [], [], []
    p = d / "panel"
    pins = read(p / "complete.json")
    choice = read(d / "frozen.json")["pick"]["P"]
    for rank, wire, rows in panel():
        assert pin(p / (rank + ".gz")) == pins[rank]
        v = load(p / (rank + ".gz"))
        assert v["ref"] == rows
        header = dict(rank=rank, donor=rows[0]["donor"], enemy=rows[0]["enemy"])
        target = lambda tag: np.array([float(t[tag]) for t in rows])
        ref = {"F": target("F"), "V": target("V")}
        allp = {}
        record = dict(**header, actions=len(rows))
        fresh = {}
        for j, key in enumerate(["E0", "E1", "E2"]):
            a = v["arms"][key]
            old = a["old"]
            m = a["selected"]
            n = a["noprune"]
            assert m["raw"] == n["raw"]
            allp["old" + key] = np.array(old["values"])
            for k in "ABC":
                values = m if k == choice else a["alternatives"][k]
                allp[k + key] = np.array(values["values"])
            oldprice = allp["old" + key]
            price = allp[choice + key]
            assert max(abs(oldprice - target(key))) < 1.0e-5
            record[key + "regret"] = ref["V"][price.argmin()] - ref["V"].min()
            record[key + "mae"] = abs(price - ref["V"]).mean()
            record[key + "selected"] = price.argmin()
            record[key + "saved"] = ref["V"][oldprice.argmin()] - ref["V"][price.argmin()]
            ss = m["stats"]
            proof.append(
                dict(
                    **header,
                    depth=j,
                    calls=ss["net_calls"],
                    zero=a["zeros"],
                    actions=ss["actions"],
                    decisions=ss["cache"],
                    trials=ss["trials"],
                    all_trials=n["stats"]["trials"],
                    all_calls=n["stats"]["net_calls"],
                    edges=ss["tail_edges"],
                    proof=a["proof"],
                )
            )
            fresh[key] = np.mean([t["values"] for t in v["self"][j]], axis=0)
            record[key + "own"] = fresh[key][price.argmin()]
            record[key + "same"] = fresh["E0"][price.argmin()]
            record[key + "pool"] = fresh[key].mean()
            record[key + "ownerr"] = abs(fresh[key] - price).mean()
        for t in ["T0", "T1"]:
            allp[t] = target(t)
        for name, q in allp.items():
            for b, y in ref.items():
                i, k = np.triu_indices(len(y), k=1)
                mask = abs(y[i] - y[k]) > 1.0e-7
                concord = 0.5 + 0.5 * np.sign(y[i] - y[k]) * np.sign(q[i] - q[k])
                quality.append(
                    dict(
                        **header,
                        method=name,
                        ref=b,
                        mae=np.mean(abs(y - q)),
                        mse=np.mean((y - q) ** 2),
                        regret=y[q.argmin()] - y.min(),
                        hit=float(y[q.argmin()] - y.min() < 1.0e-7),
                        concord=concord[mask].sum(),
                        pairs=mask.sum(),
                        actions=len(y),
                    )
                )
        for i, r in enumerate(rows):
            bypath.append(
                dict(
                    **header,
                    i=i,
                    path=r["path"],
                    paid=r["paid"],
                    kind=r["kind"],
                    **{k: t[i] for k, t in allp.items()},
                    **{k: v0[i] for k, v0 in ref.items()},
                    **{"exec" + k: v0[i] for k, v0 in fresh.items()},
                )
            )
        record.update(
            gain02=record["E0regret"] - record["E2regret"],
            gain12=record["E1regret"] - record["E2regret"],
            exec02=record["E0own"] - record["E2own"],
            mae02=record["E0mae"] - record["E2mae"],
        )
        root.append(record)
        a = v["proposals"]
        first, second = map(np.array, a["menus"])
        added = set(second) - set(first)
        p0, p1 = [np.array(t["values"]) for t in a["estimates"]]
        y = (p0 + p1) / 2
        gain = lambda b, c: c[first[b[first].argmin()]] - c[second[b[second].argmin()]]
        proposal.append(
            dict(
                **header,
                slots=len(first),
                nodes=a["work"][0],
                edges=a["work"][1],
                frontier=a["work"][2],
                extra_ns=a["work"][3],
                new=len(added),
                better=y[first].min() - y[second].min(),
                cross=(gain(p0, p1) + gain(p1, p0)) / 2,
            )
        )
    table(DOC / "MOVES.csv", bypath)
    table(DOC / "ROOTS.csv", root)
    table(DOC / "RESOURCE.csv", proposal)
    table(DOC / "PRUNING.csv", proof)
    prices = []
    for name, b in sorted(set((r["method"], r["ref"]) for r in quality)):
        z = [r for r in quality if (r["method"], r["ref"]) == (name, b)]
        avg = lambda k: float(np.mean([r[k] for r in z]))
        prices.append(
            dict(
                method=name,
                reference=b,
                mae=avg("mae"),
                rmse=np.sqrt(avg("mse")),
                action_mae=sum(r["mae"] * r["actions"] for r in z) / sum(r["actions"] for r in z),
                action_rmse=np.sqrt(
                    sum(r["mse"] * r["actions"] for r in z) / sum(r["actions"] for r in z)
                ),
                regret=avg("regret"),
                hit=sum(int(t["hit"]) for t in z),
                rank=avg("concord") / avg("pairs"),
            )
        )
    table(DOC / "PRICE.csv", prices)
    rsum = {
        key: interval(root, key, "donor")
        for key in root[0]
        if key.endswith(("own", "same", "pool", "saved", "ownerr", "02", "12"))
    }
    rsum.update(
        resource=interval(proposal, "cross", "donor"),
        new=sum(r["new"] for r in proposal),
        better=int(sum(r["better"] > 0 for r in proposal)),
        worse=int(sum(r["better"] < 0 for r in proposal)),
        gains=int(sum(r["gain02"] > 0 for r in root)),
        losses=int(sum(r["gain02"] < 0 for r in root)),
        changed=int(sum(r["E0selected"] != r["E2selected"] for r in root)),
    )
    return rsum


def timings(d):
    p = d / "timing"
    b = read(p / "complete.json")["blocks"]
    totals = []
    details = []
    for i in range(b):
        block = read(p / f"block{i}.json")
        for z in block:
            for m in MODES:
                s = z["runs"][m]["stats"]
                details.append(
                    dict(
                        block=i,
                        rank=z["rank"],
                        position=z["order"].index(m),
                        mode=m,
                        **{
                            k: s[k]
                            for k in "carry front offer tail_nodes tail_edges net_calls net_ns ns wall".split()
                        },
                    )
                )
    table(DOC / "TIME-ROOTS.csv", details)
    for m in MODES:
        data = [x for x in details if x["mode"] == m]
        sums = lambda k: sum(x[k] for x in data)
        block = [sum(x["ns"] for x in data if x["block"] == i) / 28e6 for i in range(b)]
        per = [x["ns"] for x in data]
        calls = sums("net_calls")
        totals.append(
            dict(
                mode=m,
                carry=data[0]["carry"],
                front=data[0]["front"],
                offer=data[0]["offer"],
                edges=sums("tail_edges") // b,
                n=calls // b,
                edges_per_call=sums("tail_edges") / calls,
                net_us=sums("net_ns") / calls / 1000,
                net_ms=sums("net_ns") / len(data) / 1e6,
                ms=np.mean(per) / 1e6,
                median_ms=np.median(per) / 1e6,
                wall_ms=sums("wall") / len(data) / 1e6,
                **{f"block{i}": v for i, v in enumerate(block)},
            )
        )
    table(DOC / "TIME.csv", totals)


if __name__ == "__main__":
    d = OUT / sys.argv[1]
    if sys.argv[2] == "results":
        z = dict(solve=comparisons(d), teacher=teacher(d))
        write(DOC / "RESULTS.json", z)
    elif sys.argv[2] == "double":
        write(DOC / "SIGNED.json", teacher(d, True))
    else:
        timings(d)
