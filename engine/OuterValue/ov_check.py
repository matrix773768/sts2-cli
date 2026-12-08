"""Engineering acceptance on the 128 training-domain pilot worlds."""
from collections import Counter
from time import perf_counter

import numpy as np
import torch

from ov_paths import OUT, open_pin, read, save, sha
from ov_eval import actions, assay_summary, early_growth_examples, growth_metrics, neural, numpy, references
from ov_features import FrozenBV, HORIZONS, RESOURCE_SCALE, anchors, root_floor, query_lock, target_vector
from ov_infer import ResearchPredictor, evaluate
from ov_labels import asset_cover, label
from ov_model import OV64, Panel, objective, metric


def acceptance():
    start = perf_counter()
    pilot = read(OUT / "pilot.json")
    assert pilot["produced"] == 128 and pilot["stats"]["resolved"] == 128 and pilot["stats"]["parity"] == 8
    records = [read(open_pin(r["file"])) for r in pilot["pins"]]
    assay = assay_summary(records)
    assert all(assay["assays"][b]["n"] > 0 for b in read(OUT / "production-freeze.json")["bosses"])
    assert not assay["missing"]
    rows, masks = Counter(), Counter()
    for record in records:
        w = record["world"]
        total, completed, boundaries = anchors(w)
        rows[(w["status"], total)] += 1
        three = w["status"] == "Death" and completed < total
        for row in w["rows"]:
            f = root_floor(row)
            for k in HORIZONS:
                masks[("beyond_act", k)] += f + k > total
                masks[("death_before_target", k)] += three and completed < f+k <= total
                masks[("observed_resource", k)] += f+k in boundaries
    assert all(masks[("death_before_target", k)] for k in HORIZONS)
    assert all(masks[("beyond_act", k)] for k in (3, 5))
    clear = next(r for r in records if r["status"] == "Boss1Clear")
    t, f, points = anchors(clear["world"])
    _, _, end_mask, _ = target_vector({"ov_pre": {"floor": t, "phase": "MapChoice"}}, clear, t, f, points)
    assert not end_mask[:3].any() and not end_mask[6:].any()
    # Same code path as independent scoring, with training-domain pilot only.
    start_data = OUT / "labels-pilot.json"
    panel = Panel("pilot", "cuda")
    device = "cuda"
    torch.manual_seed(8675)
    net = OV64(panel.build_dim).to(device)
    all_ix = torch.arange(panel.rows, device=device)
    ix = all_ix[:128]
    p, g = net(*panel.inputs(ix))
    targets = panel.targets(ix)
    ob = metric(*objective((p, g), targets))
    ob.mean().backward()
    assert all(bool(torch.isfinite(param.grad).all()) for param in net.parameters())
    torch.cuda.synchronize()
    fit_start = perf_counter()
    optimizer = torch.optim.AdamW(net.parameters(), lr=.00035, foreach=True)
    for _ in range(64):
        optimizer.zero_grad(set_to_none=True)
        loss = metric(*objective(net(*panel.inputs(ix)), targets)).mean()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 2., foreach=True)
        optimizer.step()
    torch.cuda.synchronize()
    fit_s = perf_counter()-fit_start
    # Confirm analytical baselines accept exactly the same public inputs and masks.
    tr = all_ix[:-512]
    te = all_ix[-512:]
    (cheap, conditional, g_ref), _ = references(panel, panel, tr, te)
    assert cheap.shape == conditional.shape == (len(te), 18)
    assert g_ref.shape == (len(te), 3, 5, 2) and np.isfinite(g_ref).all()
    selected = next((r, row) for r in records for row in r["world"]["rows"]
                    if row["ov"]["kind"] == "route" and len(row["ov"]["candidates"]) > 1)
    r, row = selected
    total, _, _ = anchors(r["world"])
    kwargs = dict(public=row["ov_pre"], nodes=r["world"]["maps"][row["pre"]["map"]],
                  options=row["ov"]["candidates"], kind="route", behavior=r["spec"]["epsilon"],
                  floor=root_floor(row), total=total)
    bv = FrozenBV(device)
    r1 = evaluate(net, bv, **kwargs)
    noisy = kwargs | {"public": kwargs["public"] | {"next_enemy": "private", "world_seed": 123, "future_Z": .9}}
    assert r1 == evaluate(net, bv, **noisy)
    off_menu = kwargs["options"][0] | {"node": len(kwargs["nodes"]) + 1}
    private = kwargs["options"][0] | {"projection": {"boss": "future_boss", "monster_visits": 200}}
    for option in (off_menu, private):
        try:
            evaluate(net, bv, **(kwargs | {"options": [option]}))
        except ValueError:
            continue
        raise AssertionError("Nonpublic or off-menu candidate was scored")
    # Candidate diagnostics use an engineering-only view of two pilot sources.
    sample = records[:4]
    a, metadata, info = label(sample, bv, "confirm")
    assert info["unvisited_candidates"] and not a["mask"][[i for i, v in enumerate(metadata) if "alt" in v]].any()
    candidate = Panel.__new__(Panel)
    candidate.data = {k: torch.from_numpy(v).to(device) for k,v in a.items()}
    candidate.metadata, candidate.device, candidate.rows = metadata, device, len(metadata)
    all_candidates = torch.arange(candidate.rows, device=device)
    pred, grows = neural(net, candidate)
    y, y_mask, growth, gmask = map(numpy, candidate.targets(all_candidates))
    q = a["query"][a["original"]]
    summary, rankings = actions(candidate, pred, grows, q, y, y_mask)
    assert rankings and all(len(r["predictions"]) == r["n"] for r in rankings)
    assert any(r["positive_support"]["n"] for r in summary.values())
    absolute = a["bv"][a["original"], :, 0]
    actual = np.array(["alt" not in m for m in metadata])
    metrics = growth_metrics(absolute[actual], q[actual], gmask[actual], growth[actual],
                             {"OV64": grows[actual], "zero": np.zeros_like(growth[actual])}, y[actual,:3].astype(bool))
    assert metrics["3/Boss"]["common"] > 0
    evidence = early_growth_examples([m for m in metadata if "alt" not in m], q[actual], growth[actual], gmask[actual])
    assert "Boss" in evidence
    cover = asset_cover(records)
    save(OUT / "engineering.json", dict(passed=True, pilot=sha(OUT / "pilot.json"), labels=sha(start_data),
        legality=pilot["stats"], assays=assay, verified_bosses=pilot["bosses"], coverage=cover,
        floor_status={str(k): v for k,v in rows.items()}, masks={str(k): v for k,v in masks.items()},
        absent_actions_have_no_training_labels=True, private_metadata_invariance=True, illegal_node_rejected=True,
        candidate_cannot_override_public_query_context=True,
        full_candidate_rank_rails=True, ips_masks_follow_support=True,
        probe_gpu_updates=64, probe_updates_s=64/fit_s, query_panel=query_lock(),
        wall_s=perf_counter()-start))
    print("engineering checks passed", panel.rows, "updates/s", 64/fit_s, flush=True)


def sealed_inference():
    torch.set_num_threads(1)
    analysis = read(OUT / "confirmation-analysis.json")
    confirm = read(OUT / "production-confirm.json")
    frozen = read(open_pin(analysis["rankings"]))
    paths = {r["spec"]["seed"]: r["file"] for r in confirm["pins"]}
    predictor = ResearchPredictor("cpu")
    checks = []
    for kind in ("route", "card", "rest", "smith"):
        reference = next(r for r in frozen if r["kind"] == kind)
        record = read(open_pin(paths[reference["seed"]]))
        world = record["world"]
        row, = (r for r in world["rows"] if r["step"] == reference["step"])
        total, _, _ = anchors(world)
        floor = root_floor(row)
        begin = perf_counter()
        actual = predictor.score(row["ov_pre"], world["maps"][row["pre"]["map"]], row["ov"]["candidates"],
                                 kind, record["spec"]["epsilon"], floor, total)
        seconds = perf_counter() - begin
        scores = {p["id"]: p for p in reference["predictions"]}
        errors = []
        for item in actual:
            saved = scores[item["id"]]
            values = saved["predictions"]
            errors.extend((abs(item["real_boss_win"]-values[5]), abs(item["remaining_floors"]/total-values[3]),
                           abs(item["terminal_boss_progress"]-values[4])))
            assert set(item["horizons"]) == {k for k in HORIZONS if floor+k <= total}
            for j,k in enumerate(HORIZONS):
                if k not in item["horizons"]:
                    continue
                horizon = item["horizons"][k]
                errors.append(abs(horizon["survival"]-values[j]))
                for index, (name, scale) in enumerate(zip(("hp","max_hp","gold","potions"), RESOURCE_SCALE, strict=True)):
                    errors.append(abs(horizon["resources_if_alive"][name]/scale-values[6+4*j+index]))
                for q, change in enumerate(horizon["delta"]):
                    p, w = saved["growth"][j][q]
                    errors.extend((abs(change["death_probability_delta"]-p), abs(change["terminal_HP_delta"]/20-w)))
        assert max(errors) < .0003, (kind, max(errors))
        win = min(actual, key=lambda a: (-a["real_boss_win"],a["id"]))["id"]
        mixed = min(actual, key=lambda a: (-a["diagnostic_mix"],a["id"]))["id"]
        checks.append(dict(kind=kind, seed=reference["seed"], step=reference["step"], candidates=len(actual),
                           max_normalized_error=max(errors), seconds=seconds, same_win_top=win==reference["win"],
                           same_mix_top=mixed==reference["mix"]))
    save(OUT / "sealed-inference-check.json", dict(passed=True, model=sha(OUT / "model-sealed.json"), rows=checks))
    print("sealed CPU inference passes", checks, flush=True)


if __name__ == "__main__":
    import sys
    sealed_inference() if len(sys.argv) > 1 and sys.argv[1] == "sealed" else acceptance()
