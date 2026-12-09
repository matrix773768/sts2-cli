"""Paired Act I + Hive runs with a frozen model on proven pure card rewards."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from multiprocessing.util import Finalize
import os
from time import perf_counter
import traceback

import numpy as np
import torch

from rank_job import ROOT, open_pin, output, pin, read, save
from rank_model import ARMS, SCHEMA, Scalar, context
from bv_features import BuildBatch, Codec
from act2_play import Lab, ARMS as LEGACY, without_times
from rank_inventory import DEFENSE, RESOURCES
from rank_native import write_gzip
from rank_eval import sample_interval

LEGAL = [f"PickCardReward {{ idx: Some({i}) }}" for i in range(3)] + ["PickCardReward { idx: None }"]
MODES = {"identity": (4022890000, 4), "smoke": (4022891000, 8), "natural": (4022900000, 512)}
FROZEN = None
LAB = None
MODEL = None
GENERATION = 0


@torch.inference_mode()
def score(menu):
    state = menu["public"]
    if state["act"] == 2:
        state = state | {"region": "HIVE", "weak_limit": 2}
    source = menu["decision"]
    codec = Codec()
    indices, ctx = [], []
    additions = []
    for option in source["candidates"]:
        after = state | option["projection"]
        additions.append(after["deck"][-1]["kind"] if option["id"] != 3 else None)
        indices.append(codec.add_build(after))
        ctx.append(context(after, after["max"]))
    build = BuildBatch(tuple(torch.from_numpy(a) for a in codec.build_arrays()))
    results = MODEL(build.builds(torch.tensor(indices)), torch.tensor(ctx, dtype=torch.float32))[:, 2]
    return results.tolist(), additions


def admit(request):
    details = request["rank_card"]
    before = request["public"]
    if (details["legal"] != LEGAL or details["mask"] is not None or details["bundles"] is not None
            or not details["faces"] or len(details["faces"]) != 3):
        return "menu_outside_plain_contract"
    if details["event"]:
        return "special_event_reward"
    if not details["pure"]:
        return "native_branch_changes_other_state"
    ids = [x["id"] for x in request["decision"]["candidates"]]
    assert ids == list(range(4))
    for option in request["decision"]["candidates"]:
        post = option["projection"]
        if post is None or any(before[k] != post[k] for k in RESOURCES):
            return "missing_or_resource_changing_projection"
        joined = len(before["deck"])
        i = option["id"]
        if (post["deck"][:joined] != before["deck"] or len(post["deck"]) != joined+int(i != 3)
                or (i != 3 and post["deck"][-1]["kind"] != details["faces"][i][0])):
            return "deck_change_outside_plain_contract"
    return "admitted"


class Natural(Lab):
    rank = False

    def __init__(self, path, artifact):
        super().__init__(path, open_pin(artifact["binary"]), open_pin(artifact["proof"]))

    def run(self, job, arm):
        return super().run(job | {"rank_card": True} if self.rank else job, arm)

    @contextmanager
    def mode(self, rank):
        self.rank = rank
        try:
            yield
        finally:
            self.rank = False

    def controller(self, label, scope, readout):
        if not self.rank:
            return super().controller(label, scope, readout)

        def choose(request):
            tick = perf_counter()
            base = request["decision"]["base"]
            assert request["decision"]["kind"] == "card"
            reason = admit(request)
            values, faces = [], []
            chosen = base
            if reason == "admitted" and MODEL is not None:
                values, faces = score(request)
                assert len(values) == 4 and np.isfinite(values).all()
                chosen = max(range(4), key=lambda i: (values[i], i == base, -i))
            return chosen, dict(step=request["step"], base=base, choice=chosen, kind="card", reason=reason,
                                scores=values, faces=faces, seconds=perf_counter()-tick, request=request)

        return choose

    def verify_outside(self, seed, world, scope, *, act2=False):
        if not self.rank:
            return super().verify_outside(seed, world, scope, act2=act2)
        original = self.bridge.requests
        requests = {item["step"]: item for item in original}
        verification = []
        rows = {r["step"]: r for r in world["rows"]}
        for step, row in rows.items():
            base = row["ov"]["base"]
            if row["ov"]["kind"] == "card":
                receipt = requests[step]
                ask = receipt["request"]
                assert ask["public"] == row["ov_pre"] and ask["decision"] == row["ov"]
                assert ask["rank_card"]["legal"] == row["menu"] and ask["rank_card"]["mask"] == row["mask"]
                assert receipt["reason"] == admit(ask)
                assert receipt["choice"] == row["action"]
                if receipt["reason"] == "admitted" and MODEL is not None:
                    values, _ = score(ask)
                    assert values == receipt["scores"]
                    assert receipt["choice"] == max(range(4), key=lambda i: (values[i], i == base, -i))
                else:
                    assert row["action"] == base
                verification.append(receipt)
            else:
                assert row["action"] == base and step not in requests
                verification.append(dict(step=step, choice=base))
        assert all(step in rows for step in requests)
        try:
            self.bridge.requests = verification
            return super().verify_outside(seed, world, "card", act2=False)
        finally:
            self.bridge.requests = original


def cleanup():
    global LAB
    if LAB is not None:
        current = LAB
        LAB = None
        try:
            current.close()
        except OSError as err:
            print("natural native stream close", type(err).__name__, str(err), flush=True)


def get_lab():
    global GENERATION, LAB
    if LAB is None:
        GENERATION += 1
        path = output()/"runtime"/str(os.getpid())/str(GENERATION)
        path.mkdir(parents=True)
        LAB = Natural(path, FROZEN)
    return LAB


def initialize(artifact, checkpoint):
    global FROZEN, MODEL
    FROZEN = artifact
    Finalize(None, cleanup, exitpriority=100)
    torch.set_num_threads(1)
    if checkpoint is not None:
        MODEL = Scalar().eval()
        loaded = torch.load(open_pin(checkpoint), map_location="cpu", weights_only=False)
        assert loaded["schema"] == SCHEMA
        MODEL.load_state_dict(loaded["state"], strict=True)


def summarize(record):
    world = record["world"]
    before = world["act2_milestones"]
    counts = Counter()
    counts["clear_act1"] = int(before["boss1"] is not None)
    counts["enter_act2"] = int(before["act2_ready"] is not None)
    counts["clear_act2"] = int(before["boss2"] is not None)
    counts["resolved"] = int(record["status"] in {"Death", "Boss2Clear"})
    inventory = world["ov_end"]
    counts.update(dict(deck=len(inventory["deck"]), relics=len(inventory["relics"]), gold=inventory["gold"],
                       max_hp=inventory["max"], terminal_hp=inventory["hp"], service_s=record["service_s"],
                       upgraded_cards=sum(card["level"] > 0 for card in inventory["deck"])))
    entries = {r["step"]: r["entry"]["act"] for r in world["ov_fights"]}
    for fight in world["settled"]:
        act = entries[fight["entry_step"]]
        tag = f'act{act}/{fight["room"]}'
        loss = fight["entry"]-(fight["hp"] if fight["win"] else 0)
        counts[tag+"/visits"] += 1
        counts[tag+"/net_loss"] += loss
        counts[tag+"/death"] += int(not fight["win"])
        counts[tag+"/potions"] += fight["potions"]
        counts["active_potions"] += fight["potions"]
        if fight["room"] in ("Weak", "Normal"):
            counts["ordinary_loss"] += loss
        if fight["room"] == "Elite":
            counts["elite_visits"] += 1
            counts["elite_loss"] += loss
        if fight["room"] == "Boss":
            counts[f"reached_boss{act}"] = 1
    for row in world["rows"]:
        choice = row["menu"][row["action"]]
        if choice.startswith("RestOption { idx: ") and row["offers"]["rest"]:
            selected = row["offers"]["rest"][int(choice.removeprefix("RestOption { idx: ").removesuffix(" }"))]
            counts["camp_rest"] += int(selected == "Rest")
            counts["camp_smith_opened"] += int(selected.startswith("Smith"))
        if choice.startswith("SmithCard {"):
            before_levels = sum(c["level"] for c in row["ov_pre"]["deck"])
            after_levels = sum(c["level"] for c in row["ov_post"]["deck"])
            counts["camp_upgrades"] += max(0, after_levels-before_levels)
        if not choice.startswith("PickCardReward"):
            continue
        counts["card_menus_total"] += 1
        options = (row["ov"] or {}).get("candidates", [])
        before_deck = row["ov_pre"]["deck"]
        available = [o["id"] for o in options if o.get("projection") and
                     len(o["projection"]["deck"]) == len(before_deck)+1 and
                     (o["projection"]["deck"][-1]["kind"] in DEFENSE or o["projection"]["deck"][-1]["block"] > 0)]
        actual_defense = len(row["ov_post"]["deck"]) > len(before_deck) and +            any(card["kind"] in DEFENSE or card["block"] > 0 for card in row["ov_post"]["deck"][len(before_deck):])
        counts["defense_opportunities_projectable"] += bool(available)
        counts["defense_picks"] += actual_defense
    for request in record["model_requests"]:
        counts["card_contract/"+request["reason"]] += 1
        counts["readout_s"] += request["seconds"]
        counts["changed_card_choices"] += request["choice"] != request["base"]
    return dict(counts)


def one(seed):
    pair, metrics, errors = {}, {}, {}
    order = ("Old", "Relative") if seed % 2 == 0 else ("Relative", "Old")
    for label in order:
        try:
            lab = get_lab()
            with lab.mode(label == "Relative"):
                candidate = lab.cross_act(seed, LEGACY["Legacy-A2"], chance=True, match_legacy=False)
            pair[label] = candidate
            if not candidate["verified"]:
                errors[label] = candidate.get("error", candidate["status"])
                cleanup()
                continue
            metrics[label] = summarize(candidate)
        except Exception as err:
            errors[label] = traceback.format_exc()
            if isinstance(err, (RuntimeError, OSError)):
                cleanup()
    if not errors and MODEL is None:
        old = pair["Old"]["world"]
        new = pair["Relative"]["world"]
        for key in ("tape", "status", "settled", "ov_end", "act2_milestones", "ov_fights", "rows", "search_log"):
            assert without_times(old[key]) == without_times(new[key]), (seed, key)
    path = output()/"worlds"/f"{seed}.json.gz"
    write_gzip(path, dict(seed=seed, pair=pair, metrics=metrics, errors=errors))
    if errors:
        print(seed, errors, flush=True)
    return dict(seed=seed, metrics=metrics, errors={a: s.splitlines()[-1] for a, s in errors.items()},
                statuses={a: r["status"] for a, r in pair.items()}, raw=pin(path))


def boss_conversion(old, relative):
    report = {}
    draws = np.random.default_rng(232305).integers(len(old["clear_act1"]), size=(20000, len(old["clear_act1"])))
    for act in (1, 2):
        reached, clear = f"reached_boss{act}", f"clear_act{act}"
        sample = []
        row = {}
        for label, values in (("Old", old), ("Relative", relative)):
            arrivals, victories = values.get(reached, np.zeros(draws.shape[1])), values[clear]
            assert (victories <= arrivals).all()
            n, won = int(arrivals.sum()), int(victories.sum())
            row[label] = dict(reached=n, wins=won, rate=won/n if n else None)
            denom = arrivals[draws].sum(1)
            sample.append(np.divide(victories[draws].sum(1), denom, out=np.full(len(draws), np.nan), where=denom!=0))
        if all(value["rate"] is not None for value in row.values()):
            row["difference"] = row["Relative"]["rate"] - row["Old"]["rate"]
            row["difference_ci"] = np.nanpercentile(sample[1]-sample[0], [2.5, 97.5]).tolist()
        report[str(act)] = row
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("wire")
    parser.add_argument("--seal")
    parser.add_argument("--smoke")
    parser.add_argument("--admission-revision")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    assert 1 <= args.workers <= 12
    started = perf_counter()
    artifact_path = ROOT/args.wire/"artifact.json"
    artifact = read(artifact_path)
    first, count = MODES[args.mode]
    selected, seal_ref, smoke_ref, revision_ref = None, None, None, None
    if args.mode != "identity":
        seal_ref = ROOT/args.seal/"result.json"
        seal = read(seal_ref)
        if args.admission_revision:
            revision_path = ROOT/args.admission_revision
            revision = read(revision_path)
            revision_ref = pin(revision_path)
            assert revision["kind"] == "user-authorized research-only natural comparison"
            assert revision["development_seal"] == pin(seal_ref) and revision["natural_domain"] == list(MODES["natural"])
            selected = dict(arm="Delta", **seal["best"]["Delta"])
            assert revision["selected"] == {k: selected[k] for k in ("arm", "step", "checkpoint")}
        else:
            assert seal["deployment_evidence_gate"]
            selected = seal["deployment_representative"]
        assert selected["arm"] in ARMS
    if args.mode == "natural":
        smoke_ref = ROOT/args.smoke/"result.json"
        smoke = read(smoke_ref)
        assert smoke["passed"] and smoke["selected"] == selected and smoke["arm_scope"]["mode"] == "smoke"
        assert smoke.get("admission_revision") == revision_ref
    (output()/"worlds").mkdir()
    cfg = dict(mode=args.mode, seeds=[first, count], verification="FULL")
    plan = dict(arm_scope=cfg, wire=pin(artifact_path), seal=pin(seal_ref) if seal_ref else None,
                route_smoke=pin(smoke_ref) if smoke_ref else None, selected=selected, workers=args.workers,
                admission_revision=revision_ref)
    save(output()/"plan.json", plan)
    records, completed = [], []
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize,
                             initargs=(artifact, selected["checkpoint"] if selected else None)) as workers:
        for record in workers.map(one, range(first, first+count)):
            records.append(record)
            if not record["errors"] and all(r["resolved"] for r in record["metrics"].values()):
                completed.append(record)
            if len(records) <= 4 or len(records) % 16 == 0:
                print(args.mode, len(records), count, "FULL settled pairs", len(completed), flush=True)
    if not completed:
        metrics = {}
        conversions = {}
    else:
        names = sorted({name for r in completed for arm in r["metrics"].values() for name in arm})
        old, relative = ({name: np.array([r["metrics"][arm].get(name, 0) for r in completed]) for name in names}
                         for arm in ("Old", "Relative"))
        seeds = np.array([r["seed"] for r in completed])
        metrics = {name: dict(old=float(old[name].mean()), relative=float(relative[name].mean()),
                              difference=sample_interval(relative[name]-old[name], seeds, 232303))
                   for name in names if old[name].any() or relative[name].any()}
        conversions = boss_conversion(old, relative)
    passed = len(completed) == count and metrics.get("card_contract/admitted", {}).get("relative", 0) > 0
    save(output()/"result.json", dict(**plan, records=records, completed=len(completed), passed=passed,
         metrics=metrics, boss_conversion=conversions, wall_s=perf_counter()-started))


if __name__ == "__main__":
    main()
