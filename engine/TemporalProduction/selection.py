"""Pick four distinct real-C endpoints using public menus only."""
from collections import Counter
from itertools import zip_longest

VERSION = "public-four-live-v1"
MAX_PER_FIGHT = 12
NEAR_HP = 1.5
LOW_BUCKET = 8


def endpoint_delta(a, b):
    def monsters(board):
        return board["enemies"]

    def inventory(board):
        return (board["hp"], board["block"], board["energy"], board["stars"], board["gold"],
                board["hand"], board["top"], board["bottom"], board["exhaust"], board["potions"])

    aa, bb = inventory(a), inventory(b)
    resource = (abs(aa[0] - bb[0]) + abs(aa[1] - bb[1]) + 2 * abs(aa[2] - bb[2])
                + 2 * abs(aa[3] - bb[3]) + abs(aa[4] - bb[4]) / 5
                + sum(2 * (x != y) + abs(len(x) - len(y)) for x, y in zip(aa[5:], bb[5:])))
    mechanism = sum(a[k] != b[k] for k in ("powers", "relics", "choice", "phase"))
    for x, y in zip_longest(monsters(a), monsters(b), fillvalue=None):
        if x is None or y is None:
            mechanism += 5
            continue
        resource += abs(x["hp"] - y["hp"]) / 2 + abs(x["block"] - y["block"]) / 2
        mechanism += 3 * ((x["hp"] > 0) != (y["hp"] > 0))
        mechanism += sum(x[k] != y[k] for k in ("kind", "intent", "previous_intent",
                                                  "consecutive", "visible_intents", "powers", "attack"))
    return resource, mechanism


def choose(seed, offset, logs, actual, digest):
    """Selection never receives scores beyond the observed menu or any termination label."""
    stats = Counter()
    used_traces, used_natural = set(), set()
    taken = []
    for log, values in logs:
        stats["menus"] += 1
        if not log["has_reference"]:
            stats["no_reference"] += 1
            continue
        if "chosen" not in log:
            stats["no_deployment"] += 1
            continue
        step, current = log["step"], log["chosen"]
        opts = log["options"]
        base = opts[current]
        if base["end"].get("terminal"):
            stats["terminal_deployment"] += 1
            continue
        pre = tuple(actual[:step])
        chosen_path = tuple(base["actions"])
        natural_trace = pre + chosen_path
        step_c = len(natural_trace) - 1
        actual_route_matches = tuple(actual[step:step_c+1]) == chosen_path
        if not actual_route_matches:
            raise ValueError(f"O96 deploy route differs: {seed}/{offset}/{step}")
        if step_c in used_natural:
            stats["reused_natural_C"] += 1
            continue
        if "temp2a_public_root" not in log:
            stats["fewer_than_four_live"] += 1
            continue
        if len(taken) == MAX_PER_FIGHT:
            stats["root_cap"] += 1
            continue
        unique = {digest(base["end"])}
        physical = {natural_trace}
        candidates = []
        for i, option in sorted(enumerate(opts), key=lambda t: (abs(values[t[0]] - values[current]), t[0])):
            if i == current or option["end"].get("terminal"):
                continue
            path = pre + tuple(option["actions"])
            # Previously used or repeated physical prefixes have a single MC identity.
            if path in used_traces or path in physical:
                stats["reused_physical_candidate"] += 1
                continue
            key = digest(option["end"])
            # The native menu also eliminates its own exact CombatState duplicates.
            # A matching full public C is treated conservatively as duplicate even when native exact differs.
            if key in unique:
                stats["matching_public_candidate"] += 1
                continue
            unique.add(key)
            physical.add(path)
            change = endpoint_delta(base["end"], option["end"])
            candidates.append(dict(index=i, gap=abs(values[i] - values[current]), path=path,
                                   resources=change[0], mechanisms=change[1]))
        if len(candidates) < 3:
            stats["fewer_than_four_distinct"] += 1
            continue

        near = candidates.pop(0)
        diverse = max(candidates, key=lambda r: (r["resources"] + 2 * r["mechanisms"],
                                                  r["mechanisms"], -r["gap"], -r["index"]))
        candidates.remove(diverse)
        low_slot = int(digest([seed, offset, step, VERSION])[:8], 16) % LOW_BUCKET == 0
        if low_slot:
            third = min(candidates, key=lambda r: (values[r["index"]], r["index"]))
            third_tag = "lower_old_tail"
        else:
            third = max(candidates, key=lambda r: (r["mechanisms"], r["resources"], -r["gap"], -r["index"]))
            third_tag = "mechanism" if third["mechanisms"] else "extra_resource"
        specs = []
        for category, item in (("deployed", dict(index=current, gap=0., resources=0., mechanisms=0)),
                               ("nearest_old", near), ("resource_tradeoff", diverse), (third_tag, third)):
            i = item["index"]
            option = opts[i]
            specs.append(dict(index=i, actions=option["actions"], C=option["end"], score=values[i],
                              gap=item["gap"], category=category, resources=item["resources"],
                              mechanisms=item["mechanisms"], rank=option["rank"],
                              reference=option["reference"]))
        used_natural.add(step_c)
        used_traces.update(item["path"] for item in (near, diverse, third))
        used_traces.add(natural_trace)
        stats["selected_roots"] += 1
        taken.append(dict(step=step, natural_c_step=step_c, root=log["temp2a_public_root"],
                          menu_count=len(opts), complete_count=len(candidates)+3,
                          search=log["stats"], choices=specs))
    return taken, dict(stats)


