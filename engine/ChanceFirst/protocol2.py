"""Frozen public candidate rules and shared cache/proof handling."""
from collections import Counter
from math import isfinite
import re
from statistics import fmean
from time import perf_counter

from paths2 import OUT, configure, open_pin, read
from chance_design import sample
from chance_runtime import Runtime
from live_runtime import normalize, proof_job
from pipeline import Native, digest


def signature(binding):
    # Used for ordering only. Distinct native rows are never collapsed.
    action = re.sub(r"hand_idx: \d+", "hand_idx", binding["action"])
    return binding["kind"], binding["card"], action


def ordered_candidates(offer):
    legal = dict(offer["bindings"])
    fallback = offer["actor"]
    ranks = list(legal)
    assert len(ranks) == len(offer["bindings"]) and fallback in legal and offer["masked"] not in legal
    choices = [fallback]
    reasons = {fallback: "native-actor-fallback"}
    immediate = {p["reveal_action"] for p in offer["prefixes"] if "event" in p and not p["prefix"]}

    def take(reason, condition):
        for a in ranks:
            if a not in choices and condition(a):
                choices.append(a)
                reasons[a] = reason
                return

    def diverse(a):
        return all(signature(legal[a]) != signature(legal[b]) for b in choices)

    take("high-actor-rank-distinct-binding", diverse)
    take("immediate-active-random", lambda a: a in immediate and legal[a]["kind"] != "end_turn" and diverse(a))
    take("different-action-or-resource", lambda a: diverse(a) and
         (legal[a]["kind"] in {"end_turn", "potion"} or any(legal[a]["kind"] != legal[b]["kind"] for b in choices)))
    for a in ranks:
        if a not in choices and diverse(a):
            choices.append(a)
            reasons[a] = "distinct-public-binding"
    for a in ranks:
        if a not in choices:
            choices.append(a)
            reasons[a] = "remaining-legal-native-slot"
    assert set(choices) == set(ranks) and len(choices) == len(ranks)
    menu = [dict(id="F" if a == fallback else str(a), path=[a], binding=legal[a],
                 rank=ranks.index(a)+1, reason=reasons[a], immediate=a in immediate) for a in choices]
    return menu


def make_keys(root, name, n):
    return [sample(root, "rep18-chance2-"+name, i) for i in range(n)]


def read_quotes(message, selected, root, keys, lane, deck):
    batches = message["first_quotes"]
    assert [x["action"] for x in batches] == [x["path"][0] for x in selected]
    buffer = []
    for branch, native in zip(selected, batches, strict=True):
        assert [row["key"] for row in native["rows"]] == keys
        for i, raw in enumerate(native["rows"]):
            row = normalize(raw, lane, deck, native["action"])
            row.update(i=i, candidate=branch["id"], policy="P-A")
            buffer.append((row, proof_job(root, row)))
    return buffer


def quotes(buffer, selected, draws):
    by = {}
    for candidate in selected:
        rs = [r for r, p in buffer if r["candidate"] == candidate["id"] and r["i"] < draws]
        if len(rs) == draws and all(p is not None and r.get("verified") and isfinite(r["quote"]) for r, p in rs):
            by[candidate["id"]] = fmean(r["quote"] for r, _ in rs)
    return by


class FirstRuntime(Runtime):
    def __init__(self, revision):
        configure()
        super().__init__()
        self.exe = open_pin(read(OUT/f"build-r{revision}.json")["binary"])
        self.bridge = Native(self.exe, True)

    def close(self):
        self.bridge.close()
        super().close()

    def inspect(self, root, selected=(), keys=(), trace=False):
        frozen, menu, _ = self.fixed_menu(root)
        assert not menu["count"] and "chosen" not in menu
        offer = None
        buffer = []
        lane = self.local.lane
        lane.clock = Counter()

        def aux(message):
            nonlocal offer, buffer
            if "first_offer" in message:
                assert offer is None
                offer = message["first_offer"]
                assert offer["tape"] == [] and offer["actor"] == menu["actor"]
                assert all(offer[x] == frozen[x] for x in ("board", "masked", "deck"))
                assert offer["stats"] == menu["stats"] and offer["prefixes"] == menu["prefixes"]
                assert offer["turn"] == menu["turn"]
                assert set(dict(offer["bindings"])) == set(range(len(frozen["menu"]))) - {frozen["masked"]}
                assert all(m["action"] == frozen["menu"][i] for i, m in offer["bindings"])
                if selected:
                    return dict(actions=[c["path"][0] for c in selected], keys=keys)
                return None
            if "first_quotes" in message:
                buffer = read_quotes(message, selected, root, keys, lane, frozen["deck"])
                return None
            return lane.outer(message)

        start = perf_counter()
        request = dict(root["job"], search=True, open=True, transition_limit=96, one_step=True, audit_root=False,
                       first_probe=True, chance_trace=trace, audit_root_public=True)
        result, _, _ = self.bridge.run(request, lane.score, aux, lane.clock)
        elapsed = perf_counter()-start
        assert offer is not None and result["audit_root_public"] == frozen
        assert result["steps"] == 1 and len(result["search_log"]) == 1
        assert digest(result["search_log"][0]["options"]) == digest(menu["options"])
        return frozen, offer, buffer, elapsed
