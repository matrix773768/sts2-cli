"""Independent temporal-C correctness gates and bounded optimizer smoke."""
import argparse
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from time import perf_counter

import numpy as np
import orjson
import torch

from temporal_features import LEGACY_ZONES, SCHEMA, WINDOWS, draw_reference, encode_public, resource_rows
from temporal_mechanics import GRAPHS
from temporal_scoring import PublicEncoder, TemporalScorer, initialized
from temporal_model import TemporalValue, linear_read
from temp_paths import LEARN, OUT, PINS, RAW, REVIEW, bind, native_context, pinned, read, save, sha


def array_equal(a, b):
    return np.array_equal(np.asarray(a, dtype=np.float64).view(np.uint64),
                          np.asarray(b, dtype=np.float64).view(np.uint64))


def tensor_equal(a, b):
    assert a.dtype == b.dtype and a.shape == b.shape
    if a.is_floating_point():
        assert torch.equal(a.contiguous().view(torch.int32), b.contiguous().view(torch.int32))
    else:
        assert torch.equal(a, b)


@lru_cache(maxsize=1)
def reviews():
    pinmap = {x["file"].split("/review/")[-1]: x["sha256"] for x in read(REVIEW / "archive.json")["workspace"]}
    out = []
    for p in sorted(REVIEW.glob("case-*/witness.json.gz")):
        key = p.relative_to(REVIEW).as_posix()
        assert sha(p) == pinmap[key]
        out.append(read(p))
    assert len(out) == 5
    return out


def archived_queries(cases):
    for c in cases:
        for s in c["scenes"]:
            log = s["search"]
            if "scoring" in log:
                yield dict(c_menu=log["options"], deck=c["entry"]["deck"],
                           score_only=not log["has_reference"]), log["scoring"]


def mechanics_and_draw(cases):
    counts = Counter()
    samples = {}
    for c in cases:
        enc = c["case"]["enc"]
        for x in c["full"].values():
            f = x["verified"]["fight"]
            assert x["verified"]["verified"]
            native = x["run"]["future_history"]
            for (_, b), packet in zip(f["cs"], native, strict=True):
                assert b["phase"] == "PlayerTurnStart" and b["round"] >= 2
                feat = encode_public(b)
                counts["published_C"] += 1
                if packet and "draw" in packet and feat.draw.mode[0] == "exact_reference":
                    assert feat.draw.quotas[0] == min(packet["draw"], 10-packet["retained"])
                    assert feat.draw.opening == packet["retained"]
                    counts["exact_opening_native_probes"] += 1
                for n, e in enumerate(feat.enemies):
                    if not e.alive:
                        assert not any(w.move for w in e.windows)
                        continue
                    enemy = b["enemies"][n]
                    samples.setdefault(enc, b)
                    tags = tuple(enemy["visible_intents"] or [enemy["intent"]])
                    assert e.current == tags
                    if enemy["attack"] is not None:
                        assert e.windows[0].preview == tuple(enemy["attack"])
                        assert all(w.preview is None for w in e.windows[1:])
                        counts["real_damage_previews"] += 1
                    for w in e.windows:
                        if w.move and w.move.name == "DISMEMBER":
                            assert w.move.raw == 30 and w.move.status == (("Wound", "discard", 3),)
                        if w.move and w.move.name == "TERROR_MOVE":
                            assert w.move.player_powers == (("Vulnerable", 99),)
                    if enemy["intent"] == "DeathBlow":
                        assert e.windows[0].move.name == "EXPLODE" and e.windows[0].move.raw is None
                        assert all(w.move is None for w in e.windows[1:])
                counts[enc] += 1
    assert counts["published_C"] == 69

    # Structural cases deliberately absent in the bounded 12J review sample.
    card = next(v for k in LEGACY_ZONES if k != "bag" for v in samples["VANTOM_BOSS"][k])
    b = deepcopy(samples["VANTOM_BOSS"])
    b.update({z: [] for z in LEGACY_ZONES})
    b.update(hand=[card]*8, top=[card], bottom=[card, card], bag=[[card, 3]],
             discard=[card]*5, exhaust=[card], powers=[], relics=[], choice=None)
    d = draw_reference(b)
    assert d.quotas == (2, 5, 5, 5) and d.opening == 8
    assert d.pools["top"][0][0] == (1.,)
    assert d.pools["bag"][0][0] == (1/3,)*3
    assert d.pools["bottom"][0][0] == (0., 0.) and d.pools["bottom"][1][0] == (1., 1.)
    assert d.pools["discard"][0] == ((0.,)*5, "exact_reference")
    assert d.pools["discard"][1] == ((0.2,)*5, "static_only")
    rows, w = resource_rows(b, 5, d)
    a = np.array(w).T
    assert len(rows) == 19 and len(set(rows)) == len(rows) and min(rows) == 6
    assert np.all(a[-1] == 1) and np.all(a[:WINDOWS, :8] == 0)
    np.testing.assert_allclose(np.cumsum(a[:WINDOWS], 0) + (np.arange(len(rows)) < 8), a[WINDOWS:2*WINDOWS])
    b["powers"] = [["Stratagem", 1]]
    masked = draw_reference(b)
    assert masked.pools["discard"][1] == ((None,)*5, "unknown")
    assert masked.pools["top"][0][0] == (1.,) and masked.pools["bottom"][1][0] == (1., 1.)
    b["choice"] = {"kind": "test"}
    assert all(mode == "unknown" for mode in draw_reference(b).mode)
    assert all(GRAPHS[k] for k in ("Vantom", "WaterfallGiant", "TerrorEel", "SkulkingColony", "PhrogParasite"))

    # Direct trigger fact assertions use a public C from each of the five fights.
    by_kind = {}
    for witness in cases:
        for arm in witness["full"].values():
            for _, board in arm["verified"]["fight"]["cs"]:
                for e in encode_public(board).enemies:
                    for event in e.events:
                        by_kind[event.name] = event
    assert by_kind["HardenedShell"].amount == 20 and by_kind["HardenedShell"].trigger == "side_start_reset"
    assert by_kind["Shriek"].amount == 75 and by_kind["Shriek"].alternate == "STUN_MOVE"
    assert by_kind["SteamEruption"].alternate == "ABOUT_TO_BLOW"
    assert by_kind["Infested"].spawn == ("Wriggler", 4, 18, 22)
    assert by_kind["Slippery"].alternate == "per_hit_cap_1"
    return dict(counts, synthetic_checks=10, mechanism_examples=list(samples))


def compare_prepared(a, b):
    assert a.positions == b.positions and a.hp == b.hp and a.features == b.features
    for k in ("weights", "rows", "windows", "moves", "alive"):
        tensor_equal(getattr(a.batch, k), getattr(b.batch, k))


def read_identity():
    random = torch.Generator().manual_seed(901)
    k = torch.randn((2, 2, 5, 3), generator=random)
    v = torch.randn((2, 2, 5, 4), generator=random)
    q = torch.randn((2, 2, 5, 3, 3), generator=random)
    weights = torch.rand((2, 9, 5), generator=random)
    weights[:, :, -1] = 0
    step, cum, global_read = linear_read(k, v, q, weights)
    for t in range(5):
        for slot in range(3):
            dots = (k * q[:, :, t, slot, None]).sum(-1)
            for j in (t, t+4) if t<4 else (8,):
                m = ((dots * weights[:, None, j])[..., None] * v).sum(2).flatten(1)
                observed = global_read[:, slot] if t==4 else (step if j<4 else cum)[:, slot, t]
                torch.testing.assert_close(m, observed, atol=3e-6, rtol=3e-6)


def native_privacy(cases, lane, Worker, model0, model1):
    scorers = [TemporalScorer(model0), TemporalScorer(model1)]
    worker = Worker(lane.exe, True)
    stats = Counter()
    details = []
    try:
        for witness in cases:
            world = witness["entry"]["job"]
            chosen = next(s for s in witness["scenes"] if len(s["board"]["bag"])>=2 and "scoring" in s["search"])
            variants = []
            for mode in ("base", "order", "rng", "salt"):
                received = []
                lane.clock = Counter()

                def score(q):
                    received.append(dict(c_menu=q["c_menu"], deck=q["deck"], score_only=q.get("score_only")))
                    return lane.score(q)

                job = dict(world, prefix=world["prefix"]+chosen["prefix"], open=True, search=True,
                           transition_limit=96, one_step=True, witness=True, detail=False, private_challenge=mode,
                           salt=917 if mode=="salt" else 129)
                played, _, _ = worker.run(job, score, lane.outer, lane.clock)
                row, = played["rows"]
                log, = played["search_log"]
                q, = received
                # The one committed action may now see the altered RNG. We only
                # compare the actual public root and speculative public queries.
                immutable = {k: row[k] for k in ("board", "full_menu", "logits", "native")}
                options = {k: v for k, v in log.items() if k != "generation_ns"}
                variants.append((immutable, options, q))
            baseline, order, rng, salt = variants
            assert baseline == order == rng == salt
            assert len(baseline[0]["board"]["bag"]) >= 2
            stats.update(native_roots=1, order_swaps=1, rng_replacements=1, shadow_salt_replacements=1,
                         menu_rows=len(baseline[2]["c_menu"]))
            for scorer in scorers:
                values = []
                for _, _, q in variants:
                    options = [o["end"] for o in q["c_menu"]]
                    packed = scorer.encoder.prepare(options, q["deck"])
                    assert packed.batch is not None
                    with torch.inference_mode():
                        prediction, diag = scorer.model(packed.batch, diagnostics=True)
                    values.append((packed, prediction, diag["q"]))
                for checked in values[1:]:
                    compare_prepared(values[0][0], checked[0])
                    tensor_equal(values[0][1], checked[1])
                    tensor_equal(values[0][2], checked[2])
            details.append(dict(enc=witness["case"]["enc"], seed=world["seed"], step=chosen["step"],
                                candidate_count=len(baseline[2]["c_menu"])))
    finally:
        worker.close()
    return dict(counts=stats, roots=details, uses_frozen_compact=True)


def eager_tests(cases, lane):
    from itertools import islice
    from pipeline import p
    from temporal_coverage import training_examples

    torch.set_num_threads(1)
    queries = list(archived_queries(cases))
    old = lane.sc.model
    t0 = initialized("T0", old)
    t1 = initialized("T1", old)
    assert t0.queries == t1.queries == PublicEncoder.queries
    assert [w.last for w in t0.queries]==[1,2,3,4,None]
    for k, x in t0.state_dict().items():
        tensor_equal(x, t1.state_dict()[k])
    scorers = [TemporalScorer(t0), TemporalScorer(t1)]
    jb_pin = next(x["weight"] for x in read(LEARN/"confirmation-seal.json")["arms"] if x["name"]=="J-B-2048-O96")
    jb = p.value()
    jb.model.load_state_dict(torch.load(pinned(jb_pin), map_location="cpu", weights_only=False)["model"])
    jb_side = TemporalScorer(initialized("T0", jb.model))
    enc = PublicEncoder()
    counts = Counter()
    for q, scores in queries:
        lane.clock = Counter()
        idx, ref = lane.score(q)
        assert array_equal(ref, scores["values"]["O96"]) and idx == scores["choice"]["O96"]
        for sc in scorers:
            for bypass in (True, False):
                oi, vs = sc.score(q, bypass=bypass)
                assert oi == idx and array_equal(vs, ref)
        jidx, jvalues = jb_side.score(q, bypass=True)
        assert jidx == scores["choice"]["J-B-2048-O96"] and array_equal(jvalues, scores["values"]["J-B-2048-O96"])
        counts["historical_menus"] += 1
        counts["historical_candidates"] += len(ref)
        counts["J-B_bypass_menus"] += 1

    # Use actual C observations in inline and serialized archival forms.
    ww = cases[0]["full"]["O96"]
    _, actual = ww["verified"]["fight"]["cs"][0]
    deck = ww["entry"]["deck"]
    a = enc.prepare([actual], deck)
    b = enc.prepare(orjson.loads(orjson.dumps([actual], option=orjson.OPT_SORT_KEYS)), deepcopy(deck))
    compare_prepared(a, b)
    hidden_noop = deepcopy(actual)
    hidden_noop.update(seed=333, physical_rng=11, draw_order=["another-hidden-order"])
    structural = deepcopy(actual)
    structural["enemies"][0]["ai_private_unread"] = {"future_move": "unknown"}
    assert encode_public(actual) == encode_public(hidden_noop) == encode_public(structural)
    for sc in scorers:
        prep = sc.encoder.prepare([actual], deck)
        other = sc.encoder.prepare([hidden_noop], deck)
        compare_prepared(prep, other)
        with torch.inference_mode():
            y, d = sc.model(prep.batch, diagnostics=True)
            z, e = sc.model(other.batch, diagnostics=True)
        tensor_equal(y, z)
        tensor_equal(d["q"], e["q"])

    # Pad a single public C via a larger candidate. A bound allows the same
    # FP32 matmul accumulation caveat as menu batching in FAST-1.
    multi = next(q for q, _ in queries if any(
        len(o["end"].get("enemies", ())) > 1 for o in q["c_menu"]))
    multis = [o["end"] for o in multi["c_menu"] if not o["end"].get("terminal")]
    wide = next(x for x in multis if sum(e["hp"]>0 for e in x["enemies"])>1)
    quiet = deepcopy(wide)
    quiet["enemies"] = []
    dead = deepcopy(wide)
    for enemy in dead["enemies"]:
        enemy["hp"] = 0
    mo = initialized("T0", old, nonzero_probe=True)
    mr = initialized("T1", old, nonzero_probe=True)
    with torch.inference_mode():
        q0 = enc.prepare([wide, dead], multi["deck"]).batch
        va, d0 = mo(q0, diagnostics=True)
        vb, d1 = mr(q0, diagnostics=True)
        tensor_equal(d0["q"], d1["q"])
        assert d0["delta"][1] == d1["delta"][1] == 0
        for model in (mo, mr):
            no = enc.prepare([quiet], multi["deck"]).batch
            tensor_equal(model(no), model(no, bypass=True))
            one = enc.prepare([wide], multi["deck"]).batch
            two = enc.prepare([wide, quiet], multi["deck"]).batch
            torch.testing.assert_close(model(one), model(two)[:1], atol=4e-5, rtol=4e-6)
    assert np.isfinite([*va.tolist(), *vb.tolist()]).all()
    read_identity()

    # CPU weights are only persisted at zero initialization. Smoke updates
    # below are not materialized and cannot reach a benchmark scorer.
    pins = []
    smoke = {}
    real = list(islice(training_examples(1), 2))
    assert len(real)==2
    training_q = enc.prepare_pairs([v[-3] for v in real], [v[-2] for v in real]).batch
    training_y = torch.tensor([v[-1] for v in real], dtype=torch.float32)
    for arch in ("T0", "T1"):
        model = initialized(arch, old)
        path = RAW / (arch+"-engineering-initial.pt")
        path.parent.mkdir(parents=True, exist_ok=True)
        prior_pin = PINS["value"]["sha256"]
        torch.save(model.engineering_state(prior_pin), path)
        restored = TemporalValue.restore(torch.load(path, map_location="cpu", weights_only=True), prior_pin)
        with torch.inference_mode():
            tensor_equal(model(q0), restored(q0))
        pins.append(bind(path))
        model.train()
        optimizer = torch.optim.AdamW(model.parameters(), lr=0.00035)
        loss_rows = []
        grad_rows = []
        from time import perf_counter
        for _ in range(3):
            tick = perf_counter()
            optimizer.zero_grad(set_to_none=True)
            loss = (model(training_q) - training_y).square().mean()
            loss.backward()
            grads = [p.grad for p in model.parameters() if p.grad is not None]
            assert grads and all(torch.isfinite(x).all() for x in grads)
            grad_rows.append(dict(delta=float(model.delta.weight.grad.norm()),
                                  key=float(model.key.weight.grad.norm()),
                                  recurrence=float(model.update[0].weight.grad.norm()) if arch=="T1" else None))
            optimizer.step()
            loss_rows.append([float(loss.detach()), perf_counter()-tick])
        assert grad_rows[-1]["key"] > 0 and grad_rows[-1]["delta"] > 0
        if arch == "T1":
            assert grad_rows[-1]["recurrence"] > 0
        smoke[arch] = dict(loss_seconds=loss_rows, gradients=grad_rows, updates=3, weights_saved=False)
    return dict(checks=counts, init_weights=pins, gradient_smoke=smoke,
                parameters={m.architecture: sum(p.numel() for p in m.parameters()) for m in (t0,t1)},
                old_params=sum(p.numel() for p in old.parameters())), mo, mr


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-native", action="store_true")
    opt = parser.parse_args()
    start = perf_counter()
    torch.set_num_threads(1)
    _, lane, Worker, _ = native_context()
    cases = reviews()
    semantic = mechanics_and_draw(cases)
    eager, model0, model1 = eager_tests(cases, lane)
    privacy = None if opt.skip_native else native_privacy(cases, lane, Worker, model0, model1)
    target = OUT / ("validation-preview.json" if opt.skip_native else "validation.json")
    save(target, dict(schema=SCHEMA, semantics=semantic, torch=torch.__version__, checks=eager, privacy=privacy,
                      seconds=perf_counter()-start))
    print("Validation", eager["checks"], privacy["counts"] if privacy else None, flush=True)


if __name__ == "__main__":
    main()
