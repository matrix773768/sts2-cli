"""Freeze card-menu groups with a production-ratio condition sample."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import chain
import random

from stability_entry import RANK1, ROOT, TP0, TP1, open_pin, output, pin, read, save


def key(*values):
    return sha256("/".join(map(str, values)).encode()).hexdigest()


def pick_sources(amount=56, excluded=()):
    ledgers = [RANK1/name/"result.json" for name in
               ("production-v1", "production-round2-v1", "production-round3-resumed-v1")]
    by_index = defaultdict(list)
    entries = [{row["index"]:row for row in read(path)["accepted"]
                if row["valid"] and row["role"] == f"train{i}"} for i,path in enumerate(ledgers,1)]
    ids = sorted(set(entries[0]) & set(entries[1]) & set(entries[2]))
    for i in ids:
        rows = [arm[i] for arm in entries]
        assert len({r["seed"] for r in rows}) == 1 and len({r["id"] for r in rows}) == 1
        # Serialized accepted menu descriptors already expose the actual production mix.
        coverage = rows[0]["coverage"]
        act = coverage.get("act") if isinstance(coverage,dict) else None
        if act not in (1,2):
            act = read(open_pin(rows[0]["menu"]))["menu"]["act"]
        by_index[act].append(rows)
    # Keep the original Acts I/II menu mixture, including tails. Sampling is
    # keyed by menu identity and constrained to distinct ancestors across both acts.
    target_2 = max(1,min(amount-1,round(amount*len(by_index[2])/len(ids))))
    chosen = []
    used = set(excluded)
    for act, target in ((2,target_2),(1,amount-target_2)):
        eligible = sorted(by_index[act], key=lambda x: key("tp11-production-v1/menu",x[0]["id"]))
        current = []
        for group in eligible:
            if group[0]["seed"] in used:
                continue
            used.add(group[0]["seed"])
            current.append(group)
            if len(current) == target:
                break
        assert len(current) == target
        chosen.extend(current)
    return chosen, [pin(p) for p in ledgers], {act:len(rows) for act,rows in by_index.items()}


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--extension",action="store_true")
    extension=cli.parse_args().extension
    baseline=ROOT/"freeze-v2/panel.json.gz" if extension else None
    excluded=[m["seeds"] for m in read(baseline)["menus"]] if extension else []
    sources, ledgers, mix = pick_sources(112 if extension else 56,excluded)
    prior = TP0/"panel/panel.json"
    fixed = read(prior)
    selection = read(TP1/"frozen-choice/selection.json")
    assert selection["mode"] == "S" and fixed["policy"]
    menus = []
    for rows in sources:
        stores = [read(open_pin(ref["menu"])) for ref in rows]
        menu = stores[0]["menu"]
        root = stores[0]["root"]
        assert len(root["alternatives"]) == 4
        assert all(x["menu"] == menu and {k:v for k,v in x["root"].items() if k!="prepare_s"}
                   == {k:v for k,v in root.items() if k!="prepare_s"} for x in stores)
        population = list(chain.from_iterable(x["scenarios"] for x in stores))
        samples = []
        for tier, n in (("N",8),("E",8),("Boss",4)):
            pool = [p for p in population if p["scenario"]["tier"] == tier and
                    all("technical" not in c for c in p["options"])]
            assert len({p["scenario"]["key"] for p in pool}) == len(pool)
            pool.sort(key=lambda x:key("tp11-production-v1/condition",menu["id"],x["scenario"]["key"]))
            assert len(pool) >= n
            samples.extend(pool[:n])
        group = []
        # Keep all conditions of one permanent candidate together for ancestor reuse.
        for option, source in enumerate(root["alternatives"]):
            for sample in samples:
                scenario = sample["scenario"]
                group.append(dict(act=menu["act"], tier=scenario["tier"], option=option, menu=menu,
                                  source=source, scenario=scenario, expected=sample["options"][option]))
        menus.append(dict(id=menu["id"], seeds=menu["seed"], group=group,
                          refs=[dict(menu=r["menu"], proof=r["proof"]) for r in rows]))
    random.Random(287151).shuffle(menus)
    cases = [row for m in menus for row in m["group"]]
    for i, case in enumerate(cases):
        case["id"] = i
    assert len(cases) == (8960 if extension else 4480)
    assert not set(excluded) & {m["seeds"] for m in menus}
    summary = dict(population_mix=mix, menus=len(menus), act_mix=Counter(m["group"][0]["act"] for m in menus),
                   strata={str(act):Counter(v["tier"] for v in cases if v["act"]==act) for act in (1,2)})
    save(output()/"panel.json.gz",dict(menus=menus, ledgers=ledgers, fixed=pin(prior), summary=summary,
         excluded=pin(baseline) if baseline else None,
         binary=fixed["binary"], proof=fixed["proof"], candidate=selection["verifier"], policy=fixed["policy"]))
    print(summary,flush=True)


if __name__ == "__main__":
    main()
