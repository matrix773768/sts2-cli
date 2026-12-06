"""Pre-outcome selection of nested deterministic pools and executable reveal prefixes."""
from importlib.util import module_from_spec, spec_from_file_location

from search_census import rank
from runtime_audit import digest
from search_study import HERE

_SPEC = spec_from_file_location("temp2a_selection", HERE.with_name("TemporalProduction") / "selection.py")
_SELECTION = module_from_spec(_SPEC)
_SPEC.loader.exec_module(_SELECTION)

CAPS = dict(D96=5, D256=3, D512=3, R=2, DR=2, EndTurn=2)
BUDGETS = (96, 256, 512)


def deterministic(m, depth):
    values = m.get("scores", m.get("diagnostic_scores", []))
    assert len(values) == m["count"]
    return [dict(id=f"D{depth}:{i}", family=f"D{depth}", budget=depth, path=o["actions"],
                 endpoint=o["end"], score=values[i], reference=o["reference"])
            for i, o in enumerate(m["options"])]


def diversity(anchor, endpoint):
    if anchor.get("terminal") or endpoint.get("terminal"):
        return (int(bool(anchor.get("terminal")) == bool(endpoint.get("terminal"))), 0, 0)
    resource, mechanism = _SELECTION.endpoint_delta(anchor, endpoint)
    return (1, -mechanism, -resource)


def retain(n, options, anchor, identity):
    if len(options) <= n:
        return options
    best = sorted(options, key=lambda r: (-r["score"], r["id"]))
    requests = [best[0]]
    if anchor is not None:
        requests += sorted(options,key=lambda r:(abs(anchor["score"]-r["score"]),r["id"]))[:2]
        requests += sorted(options,key=lambda r:(diversity(anchor["endpoint"], r["endpoint"]),r["id"]))[:2]
    requests += [x for x in best if x["reference"]]
    requests += sorted(best, key=lambda r:rank("retain",identity,r["path"]))
    unique = {t["id"]: t for t in requests}
    return list(unique.values())[:n]


def revealed(root_id, menus, paths):
    by_family = {"R": [], "DR": [], "EndTurn": []}
    barriers = {}
    for depth, m in zip(BUDGETS, menus, strict=True):
        for p in m["prefixes"]:
            if "event" not in p:
                continue
            binding = p["binding"]
            trace = tuple(p["prefix"] + [p["reveal_action"]])
            if trace in barriers:
                assert (barriers[trace]["event"],barriers[trace]["binding"]) == (p["event"],binding)
                continue
            family = "EndTurn" if binding["kind"] == "end_turn" else ("DR" if p["prefix"] else "R")
            row = dict(id=f"{family}:{len(by_family[family])}", family=family, path=list(trace),
                       budget=depth, before_reveal=len(p["prefix"]), event=p["event"],
                       binding=binding, reference=p["reference"], endpoint=None)
            by_family[family].append(row)
            barriers[trace] = row
    for mode, options in by_family.items():
        used = set()
        key = lambda o:(o["binding"]["kind"]!="card", not o["reference"], o["budget"],
                        len(o["path"]), rank("reveal",root_id,o["path"]))
        options.sort(key=key)
        spread = {}
        for o in options:
            stratum = bool(o["before_reveal"]) if mode == "EndTurn" else o["event"]
            spread.setdefault(stratum,o)
        ordered = list(spread.values()) + options
        retained = []
        for o in ordered:
            path = tuple(o["path"])
            if path in paths or path in used:
                continue
            used.add(path)
            retained.append(o)
            if len(retained) == CAPS[mode]:
                break
        paths.update(used)
        yield mode, options, retained


def choose(root, menus):
    native = [deterministic(m, hi) for hi, m in zip(BUDGETS,menus,strict=True)]
    first = menus[0]
    baseline = dict(id="BASE", family="BASE", path=[], endpoint=None)
    anchor = None
    if "chosen" in first:
        anchor = native[0][first["chosen"]]
        baseline.update(alias=anchor["id"], must_deploy=anchor["path"], public_endpoint=anchor["endpoint"],
                        score=anchor["score"])
    else:
        baseline.update(must_act=root["tape"][0], actor=True, path=root["tape"][:1])
        if native[0]:
            anchor = max(native[0], key=lambda a:a["score"])
    retained = [baseline]
    counts = {}
    paths = set()
    freeze_d96 = not first["has_reference"] and first["count"]>0
    for hi, obs in zip(BUDGETS,native,strict=True):
        key = f"D{hi}"
        add = [a for a in obs if tuple(a["path"]) not in paths]
        paths.update(tuple(a["path"]) for a in obs)
        eligible = []
        for a in add:
            same_as_base = a["id"] == baseline.get("alias") or a["path"] == baseline["path"]
            if same_as_base:
                baseline.setdefault("aliases", []).append(a["id"])
                baseline.setdefault("public_endpoint", a["endpoint"])
            else:
                eligible.append(a)
        kept = eligible if hi == 96 and freeze_d96 else retain(CAPS[key],eligible,anchor,root["id"])
        counts[key] = dict(raw=len(obs), new=len(add), nested=len(paths), kept=len(kept),
                           aliased=len(add)-len(eligible))
        retained.extend(kept)
    paths.add(tuple(baseline["path"]))
    for key, options, kept in revealed(root["id"],menus,paths):
        counts[key]=dict(raw=len(options), kept=len(kept))
        retained.extend(kept)
    if freeze_d96:
        assert counts["D96"]["raw"] == counts["D96"]["kept"] + counts["D96"]["aliased"]
    assert len({tuple(o["path"]) for o in retained}) == len(retained)
    return retained,counts
