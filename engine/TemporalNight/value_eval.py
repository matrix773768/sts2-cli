"""Common development screens and exact native replays for NIGHT value models."""
from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import replace
from time import perf_counter, sleep, time

import numpy as np
import torch

from night_paths import OUT, RAW, arm_directory, cutoff, historical, read, save, sha
from value_train import ARMS, deploy
from condition_features import EVENTS
from public_v2 import PublicEncoder
from night_menu_score import LegacyScorer, TemporalScorer
import battle_eval as native
import predict_value as prediction
from panel_contract import panels


def groups():
    pairs = dict(new=list(prediction.dev_groups(historical.OUT / "new-dev-index.json")),
                 legacy=list(prediction.heldout()))
    facts = {}
    batches = {}
    encoder = PublicEncoder()
    for tag, roots in pairs.items():
        facts[tag], rows = [], []
        for entry, root in roots:
            candidates = root["choices"]
            assert candidates[1]["category"] == "nearest_old"
            states = tuple(r["C"] for r in candidates)
            board = states[0]
            stage = "turn_1_2" if board["turn"] <= 2 else "turn_3_5" if board["turn"] <= 5 else "turn_6_plus"
            powers = {p for e in board["enemies"] if e["hp"] > 0 for p, _ in e["powers"]}
            facts[tag].append(dict(seed=root["seed"], room=root["room"], enc=root["enc"], id=root["id"],
                                   phase=stage, effects=sorted(powers.intersection(EVENTS)),
                                   hp=[c["hp"] for c in candidates], scores=[c["score"] for c in candidates],
                                   categories=[c["category"] for c in candidates]))
            rows.extend((b, entry["deck"]) for b in states)
        batches[tag] = []
        for i in range(0, len(rows), 128):
            boards, decks = zip(*rows[i:i+128], strict=True)
            packed = encoder.prepare_pairs(boards, decks)
            assert len(packed.positions) == len(boards)
            batches[tag].append((packed.batch, np.asarray(packed.hp, np.float32)))
    assert len(facts["new"]) == 1024 and len(facts["legacy"]) == 191
    p = RAW / "value/prediction-groups.json.gz"
    save(p, facts)
    save(OUT / "value/prediction-index.json", dict(path=p.relative_to(RAW).as_posix(), sha256=sha(p),
         panels={k: len(x) for k, x in facts.items()}))
    return batches, facts


def context_metrics(facts, scores):
    strata = defaultdict(list)
    for i, root in enumerate(facts):
        strata["phase/"+root["phase"]].append(i)
        for mechanism in root["effects"] or ("none",):
            strata["mechanism/"+mechanism].append(i)
    out = {}
    for key, ids in strata.items():
        source = np.array([facts[i]["seed"] for i in ids])
        y = np.array([facts[i]["hp"] for i in ids])
        p = np.array([scores[i] for i in ids])
        error = p-y
        a,b = prediction.PAIR_A,prediction.PAIR_B
        all_d = prediction.pair_columns((p[:, a]-p[:, b]).ravel(), (y[:, a]-y[:, b]).ravel())
        near = prediction.pair_columns(p[:, 0]-p[:, 1],y[:, 0]-y[:, 1])
        out[key] = dict(absolute=prediction.by_world(np.repeat(source,4),prediction.absolute(error)),
                        all_pairs=prediction.by_world(np.repeat(source,6),all_d),
                        nearest=prediction.by_world(source,near), groups=len(ids))
    return out


@torch.inference_mode()
def response(model, batches):
    """Magnitude and perturbation sensitivities on the same public tensors."""
    results = []
    for b, _ in batches[:3]:
        before, diag = model(b, diagnostics=True)
        tests = {"condition_zero": replace(b, conditions=torch.zeros_like(b.conditions)),
                 "availability_zero": replace(b, weights=torch.zeros_like(b.weights))}
        report = {name: float((model(batch)-before).square().mean().sqrt()) for name,batch in tests.items()}
        for name in ("step","cumulative","long","u","b","q","delta"):
            report[name+"_rms"] = float(diag[name].square().mean().sqrt())
        if diag["history"] is not None:
            replacement = model.recurrence_read.weight.clone()
            try:
                model.recurrence_read.weight.zero_()
                report["recurrence_zero_HP_rms"] = float((model(b)-before).square().mean().sqrt())
            finally:
                model.recurrence_read.weight.copy_(replacement)
        results.append(report)
    return results


def predict_checkpoint(arm, model, architecture, receipt, batches, facts):
    step = receipt["step"]
    directory = arm_directory(arm)
    result = directory / "prediction" / f"{step:05}.json"
    if result.exists():
        return
    t = perf_counter()
    scores = {k: prediction.predict(model, v, architecture != "B") for k,v in batches.items()}
    location = RAW / "value" / arm / "prediction" / f"{step:05}.json.gz"
    save(location, scores)
    scores_by_group = {k: prediction.detail_scores(facts[k], s) for k,s in scores.items()}
    contextual = {k: context_metrics(facts[k], s) for k,s in scores.items()}
    digest = dict(path=location.relative_to(RAW).as_posix(), sha256=sha(location))
    save(result, dict(step=step, arm=arm, seconds=perf_counter()-t, source=receipt["deployment"], raw=digest,
         outcomes=scores_by_group, context=contextual, perturbation=response(model,batches["new"]) if architecture != "B" else None))
    print(arm, step, "near", scores_by_group["new"]["all"]["nearest_old"]["delta_rmse"]["value"], flush=True)


def prepare_native(arm, architecture):
    native.OUT = arm_directory(arm)
    native.RAW = RAW / "value" / arm
    native.TemporalScorer = LegacyScorer if architecture == "B" else TemporalScorer
    native.cutoff = lambda _: cutoff("value_safe")


def battle(arm, receipt, model, architecture, stage, subset, lanes):
    prepare_native(arm, architecture)
    data = {}
    for name, entries in subset.items():
        run = native.execute(receipt["step"], stage, name, entries, model, lanes)
        if run is None:
            return None
        data[name] = native.summary(run)
    return data


def receipts(arm):
    return [read(p) for p in sorted((arm_directory(arm)/"points").glob("*.json"))]


def eval_predictions():
    inputs = groups()
    while time()+45 < cutoff("value_safe"):
        done = 0
        for arm in (*ARMS,"N4"):
            pts = receipts(arm)
            folder = arm_directory(arm)
            for p in pts:
                if not (folder/"prediction"/f'{p["step"]:05}.json').exists():
                    predict_checkpoint(arm,*deploy(arm,p),p,*inputs)
            done += (folder/"end.json").exists()
        if done == 5:
            return
        if done == 4 and (OUT/"value/N4-skipped.json").exists():
            return
        sleep(6)


def eval_battles(lanes):
    development = panels()
    while time()+75 < cutoff("value_safe"):
        done = 0
        for arm in (*ARMS,"N4"):
            folder = arm_directory(arm)
            line = folder/"battle-screen.json"
            current = {int(k):v for k,v in read(line).items()} if line.exists() else {}
            marks = ((49152,65536,40960,57344) if arm in ("N1","N2") else
                     (2048,4096,8192,16384,24576,32768) if arm in ("B","T1") else (4096,8192,16384,32768))
            point = {p["step"]:p for p in receipts(arm)}
            for step in marks:
                if step not in point or step in current:
                    continue
                model, architecture = deploy(arm,point[step])
                measured = battle(arm,point[step],model,architecture,"screen",development["screen"],lanes)
                if measured is None:
                    return
                current[step] = measured
                save(line,{str(k):v for k,v in current.items()})
                print(arm, step, "screen Hard vs JB",
                      measured["Hard"]["compared"]["JB"]["Hard"]["mean"],flush=True)
            if not current or not (folder/"end.json").exists():
                continue
            selected = native.choose(current)
            save(folder/"selection.json",selected)
            full_file = folder/"battle-full.json"
            if not full_file.exists():
                step = selected["step"]
                model, architecture = deploy(arm,point[step])
                full = battle(arm,point[step],model,architecture,"full",development["full"],lanes)
                if full is None:
                    return
                save(full_file,dict(step=step,panels=full))
                print(arm, step, "full Hard vs JB",full["Hard"]["compared"]["JB"]["Hard"]["mean"],flush=True)
            done += 1
        if done == 5 or done == 4 and (OUT/"value/N4-skipped.json").exists():
            return
        sleep(6)


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("stage",choices=("prediction","battle"))
    parser.add_argument("--lanes",type=int,default=10)
    args=parser.parse_args()
    torch.set_num_threads(1)
    if args.stage == "prediction":
        eval_predictions()
    else:
        eval_battles(args.lanes)
