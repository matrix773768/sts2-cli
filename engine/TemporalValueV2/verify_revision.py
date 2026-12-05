"""Run bounded native and CPU acceptance for TEMP-1.1 without training."""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from time import perf_counter
import argparse

from revision_paths import (ASSET, BASE, LEARN, OUT, RAW, V1_OUT, bind, native_context,
                            pinned, read, save, sha, load_v1_tool)
from asset_checks import measure, production_sample
from condition_features import CONDITION_WIDTH, EVENTS, FIELDS, RELATIVE, VALUES, encode_conditions
from public_v2 import ARCH_VERSION, FPS, SCHEMA, PublicEncoder, encode_public
from temporal_features import encode_public as encode_v1
from temporal_model import RECEIVE, WINDOWS
from temporal_scoring import PublicEncoder as EncoderV1
from value_v2 import CONDITION, FINAL_INPUT, FUSE_INPUT, QUERY_INPUT, TemporalScorer, TemporalValue

import numpy as np
import torch
reference_checks = load_v1_tool("validate")
reference_timing = load_v1_tool("performance")
archived_queries = reference_checks.archived_queries
array_equal = reference_checks.array_equal
reviews = reference_checks.reviews
tensor_equal = reference_checks.tensor_equal
dev_panel = reference_timing.dev_panel
episode = reference_timing.episode


def semantics():
    def row(species, name, amount, **changes):
        e = dict(kind=species, hp=90, max_hp=150, powers=[[name, amount]])
        e.update(changes)
        return encode_conditions(e)[EVENTS.index(name)]
    def at(row, field):
        return float(row[FIELDS.index(field)])

    slip = row("Vantom", "Slippery", 8)
    assert at(slip,"rule_valid") == at(slip,"at_trigger.cap_hp_loss") == at(slip,"reset.consume_stack") == 1
    assert np.isclose(at(slip,"at_trigger.cap"),1/40) and at(slip,"at_trigger.consume") == .25
    shell = row("SkulkingColony", "HardenedShell", 20)
    assert at(shell,"reset.every_side_start") == at(shell,"at_trigger.accumulate_hp_loss") == 1
    assert at(shell,"at_trigger.cap") == .5 and at(shell,"at_trigger.remaining_cap_known") == 0
    eel = row("TerrorEel", "Shriek", 75)
    assert at(eel,"comparison.post_damage_hp_le") == at(eel,"at_trigger.remove_power") == 1
    assert at(eel,"threshold") == .375
    assert at(eel,"first_enemy_action.skip_attack") == 1 and at(eel,"first_enemy_action.player_vulnerable_known") == 0
    assert np.isclose(at(eel,"second_enemy_action.player_vulnerable"),.99)
    steam = row("WaterfallGiant", "SteamEruption", 35)
    late = row("WaterfallGiant", "SteamEruption", 35, max_hp=999_999_999)
    assert at(steam,"trigger.owner_death") == at(steam,"at_trigger.interrupt_death") == 1
    assert at(late,"eligible") == 0 and at(late,"eligible_known") == at(late,"already_triggered") == 1
    assert at(steam,"first_enemy_action.capture_stacks") == at(steam,"second_enemy_action.damage_from_capture") == 1
    assert at(steam,"reset.one_shot") == at(steam,"first_enemy_action.remove_power") == 1
    assert at(steam,"at_trigger.remove_power") == 0
    assert at(steam,"second_enemy_action.raw_attack_known") == 0 and at(steam,"threshold_known") == 1
    spawn = row("PhrogParasite", "Infested", 4)
    assert at(spawn,"at_trigger.enemy_side_spawn_delay") == at(spawn,"first_enemy_action.skip_attack") == 1
    assert np.isclose(at(spawn,"at_trigger.spawn_count"),4/5)
    assert np.isclose(at(spawn,"at_trigger.spawn_hp_min"),18/40) and np.isclose(at(spawn,"at_trigger.spawn_hp_max"),22/40)
    assert np.isclose(at(spawn,"second_enemy_action.attacking_children"),2/5)
    assert np.isclose(at(spawn,"second_enemy_action.growing_children"),2/5)
    plow = row("CeremonialBeast", "Plow", 160)
    assert np.isclose(at(plow,"threshold"),.8) and at(plow,"comparison.post_damage_hp_le") == 1
    assert at(plow,"at_trigger.clear_strength_family") == at(plow,"first_enemy_action.skip_attack") == 1
    assert np.isclose(at(plow,"second_enemy_action.player_ringing"),1/5)
    sleep = row("LagavulinMatriarch", "Asleep", 3)
    assert at(sleep,"reset.enemy_side_end_tick_wake_and_strip_plating") == at(sleep,"at_trigger.remove_plating") == 1
    assert at(sleep,"first_enemy_action.skip_attack") == 1 and np.isclose(at(sleep,"second_enemy_action.raw_attack"),21/40)
    skittish = row("PhantasmalGardener", "Skittish", 7)
    assert at(skittish,"trigger.first_unblocked_card_attack") == at(skittish,"reset.player_side_end") == 1
    assert at(skittish,"eligible_known") == 0 and at(skittish,"at_trigger.after_attack") == 1
    assert np.isclose(at(skittish,"at_trigger.block"),7/20)
    unsupported = row("Vantom", "Shriek", 75)
    absent = row("TerrorEel", "Shriek", 75, powers=[])
    missing = row("TerrorEel", "Shriek", 75, powers=None)
    dead = row("TerrorEel", "Shriek", 75, hp=0)
    assert at(unsupported,"present") == 1 and at(unsupported,"rule_valid") == 0
    assert at(unsupported,"first_enemy_action.effect_valid") == 0
    assert at(absent,"power_observed") == 1 and at(absent,"present") == 0 and at(missing,"power_observed") == 0
    assert not dead.any()
    return dict(verified_rules=list(EVENTS), mask_cases=["unsupported_owner","absent","unknown","dead"],
                relative=list(RELATIVE))


def probe(model):
    clone = deepcopy(model).eval()
    with torch.no_grad():
        clone.delta.weight.copy_(torch.linspace(-0.12, 0.12, 64).reshape(1,64))
        if clone.architecture == "T1":
            gen = torch.Generator().manual_seed(12002)
            clone.recurrence_read.weight.copy_(torch.randn(clone.recurrence_read.weight.shape,generator=gen)*.015)
    return clone


def same_batch(a,b):
    assert a.hp == b.hp and a.positions == b.positions
    for k in ("indices","rows","weights","windows","moves","alive","conditions"):
        tensor_equal(getattr(a.batch,k),getattr(b.batch,k))
    # Persistent card intern tables may grow, while the selected row data must match.
    tensor_equal(a.batch.table[a.batch.indices.long()],b.batch.table[b.batch.indices.long()])
    for x,y in zip(a.features,b.features,strict=True):
        assert x.base == y.base and np.array_equal(x.conditions,y.conditions)


def dataflow(models, cases):
    query = next(q for q,_ in archived_queries(cases) if any(
        o["end"].get("terminal") is not True and any(
        name == "Shriek" for e in o["end"]["enemies"] for name,_ in e["powers"]) for o in q["c_menu"]))
    board = next(o["end"] for o in query["c_menu"] if o["end"].get("terminal") is not True and any(
        name=="Shriek" for e in o["end"]["enemies"] for name,_ in e["powers"]))
    deck = query["deck"]
    encoder = PublicEncoder()
    init = encoder.prepare([board],deck)
    base = init.batch
    assert torch.equal(base.to("cpu").conditions,base.conditions)
    assert encode_public(board).base == encode_v1(board)
    previous = EncoderV1().prepare([board],deck).batch
    for key in ("table","indices","rows","weights","windows","moves","alive"):
        tensor_equal(getattr(base,key),getattr(previous,key))
    changed = deepcopy(board)
    eel = next(e for e in changed["enemies"] if any(n=="Shriek" for n,_ in e["powers"]))
    eel["powers"] = [[n,a+19 if n=="Shriek" else a] for n,a in eel["powers"]]
    later = encoder.prepare([changed],deck).batch
    delta_idx = FIELDS.index("threshold")
    assert not base.conditions[:,:,EVENTS.index("Shriek"),delta_idx].equal(
               later.conditions[:,:,EVENTS.index("Shriek"),delta_idx])
    both = encoder.prepare_pairs([board,changed],[deck,deck])
    same_batch(encoder.prepare([board,changed],deck),both)
    hidden = deepcopy(board)
    hidden.update(draw_order=["secret"], future_rng=541)
    hidden["enemies"][0].update(real_move="unseen", power_counter=193)
    same_batch(init,encoder.prepare([hidden],deck))

    # Isolate the new source from all channels already present in v1.
    isolated = replace(base,conditions=later.conditions)
    result = {}
    for m in models:
        net = probe(m)
        for bad in (replace(base,conditions=base.conditions[:,:,:-1]),
                    replace(base,conditions=base.conditions.half())):
            try:
                net(bad)
                raise AssertionError("Invalid conditions accepted")
            except ValueError:
                pass
        seen = {}
        def capture(key):
            def hook(_, args):
                seen[key] = args[0]
            return hook
        hooks = [layer.register_forward_pre_hook(capture(key)) for key,layer in
                 (("query",net.query[0]),("fuse",net.fuse),("final",net.read))]
        try:
            score, d = net(base,diagnostics=True)
        finally:
            for h in hooks:
                h.remove()
        tail = torch.cat((d["u"][:,:,:WINDOWS].flatten(2),d["b"]),-1)
        tensor_equal(seen["final"][:,:,RECEIVE:],tail)
        tensor_equal(seen["query"][...,-CONDITION:],d["b"][:,:,None].expand(-1,-1,WINDOWS+1,-1))
        tensor_equal(seen["fuse"][...,:QUERY_INPUT],seen["query"][:,:,:WINDOWS])
        changed_score, after = net(isolated,diagnostics=True)
        assert not d["b"].equal(after["b"]) and not d["q"].equal(after["q"])
        assert not d["battlefield"].equal(after["battlefield"])
        assert not d["read_input"].equal(after["read_input"]) and not score.equal(changed_score)
        new_windows = base.windows.clone()
        new_windows[:,:,1,0] += 0.75
        _, phase = net(replace(base,windows=new_windows),diagnostics=True)
        assert not seen["final"][:,:,RECEIVE:RECEIVE+WINDOWS*24].equal(
            phase["read_input"][:,:,RECEIVE:RECEIVE+WINDOWS*24])
        tensor_equal(d["b"],phase["b"])
        score.sum().backward()
        gradients = dict(condition=float(net.condition.weight.grad.norm()), per_window=float(net.mechanism.weight.grad.norm()),
                         direct_per_window=float(net.read.weight.grad[:,RECEIVE:RECEIVE+WINDOWS*24].norm()),
                         direct_condition=float(net.read.weight.grad[:,-CONDITION:].norm()))
        assert all(np.isfinite(x) and x>0 for x in gradients.values())
        if m.architecture=="T1":
            with torch.no_grad():
                net.update[0].weight.mul_(0)
                _, transformed = net(base,diagnostics=True)
                tensor_equal(d["q"],transformed["q"])
                assert not d["history"].equal(transformed["history"])
        deadempty=deepcopy(board)
        deadempty["enemies"][0]["hp"]=0
        empty=deepcopy(board)
        empty["enemies"]=[]
        padded = encoder.prepare([deadempty,empty],deck).batch
        with torch.inference_mode():
            _, p = net(padded,diagnostics=True)
            assert not padded.conditions[~padded.alive].any()
            assert not p["b"][~padded.alive].any() and not p["u"][~padded.alive].any()
            assert not p["q"].permute(0,3,1,2,4)[~padded.alive].any()
            lone = encoder.prepare([empty],deck).batch
            tensor_equal(net(lone),net(lone,bypass=True))
        result[m.architecture] = dict(gradient_norms=gradients, query=seen["query"].shape[-1],
                                     fusion=seen["fuse"].shape[-1], final=seen["final"].shape[-1],
                                     nonzero_score_delta=float((changed_score-score).detach().abs().max()))
    return result


def checks_and_weights(cases,lane):
    base_pin = read(LEARN/"protocol.json")["old_C"]
    original = torch.load(pinned(base_pin),map_location="cpu",weights_only=False)["model"]
    for k,v in lane.sc.model.state_dict().items():
        tensor_equal(v,original[k])
    models = [TemporalValue(arch,original).cpu().eval() for arch in ("T0","T1")]
    for k,v in models[0].state_dict().items():
        tensor_equal(v,models[1].state_dict()[k])
    scorers = [TemporalScorer(m) for m in models]
    menu_count = candidates = 0
    for q, stored in archived_queries(cases):
        lane.clock = Counter()
        ix, values = lane.score(q)
        assert ix == stored["choice"]["O96"] and array_equal(values,stored["values"]["O96"])
        for scorer in scorers:
            for bypass in (False,True):
                choice, scores = scorer.score(q,bypass=bypass)
                assert ix==choice and array_equal(values,scores)
        menu_count += 1
        candidates += len(values)
    original_pins = read(V1_OUT/"validation.json")["checks"]["init_weights"]
    pins = {}
    q, _ = next(archived_queries(cases))
    boards = [c["end"] for c in q["c_menu"]]
    batch = scorers[0].encoder.prepare(boards,q["deck"]).batch
    for m, v1_pin in zip(models,original_pins,strict=True):
        old_weights = torch.load(pinned(v1_pin),map_location="cpu",weights_only=True)
        try:
            TemporalValue.restore(old_weights,base_pin["sha256"])
            raise AssertionError("V1 accepted by V2 restore")
        except ValueError:
            pass
        mislabeled = dict(old_weights, schema=SCHEMA, architecture_version=ARCH_VERSION)
        try:
            TemporalValue.restore(mislabeled,base_pin["sha256"])
            raise AssertionError("Mislabeled V1 weights accepted")
        except RuntimeError:
            pass
        path = RAW/(m.architecture+"-v2-engineering-initial.pt")
        if not path.is_file():
            tmp = path.with_suffix(".partial")
            torch.save(m.engineering_state(base_pin["sha256"]),tmp)
            tmp.replace(path)
        fresh = TemporalValue.restore(torch.load(path,map_location="cpu",weights_only=True),base_pin["sha256"]).eval()
        for name,v in m.state_dict().items():
            tensor_equal(v,fresh.state_dict()[name])
        with torch.inference_mode():
            tensor_equal(m(batch),fresh(batch))
        pins[m.architecture] = dict(bind(path), bytes=path.stat().st_size,
                                    parameters=sum(p.numel() for p in m.parameters()))
    return models,dict(archived_menus=menu_count, archived_candidates=candidates, checkpoint=pins,
                       frozen_old_C=base_pin, legacy_checkpoint_rejections=len(original_pins),
                       shape_rejections_for_mislabeled_v1=len(original_pins))


def native_privacy(cases,lane,Worker,models):
    scorers = [TemporalScorer(probe(m)) for m in models]
    details = []
    worker = Worker(lane.exe,True)
    try:
        for case in cases:
            world = case["entry"]["job"]
            s = next(s for s in case["scenes"] if len(s["board"]["bag"])>=2 and "scoring" in s["search"])
            variants = []
            for mode in ("base","order","rng","salt"):
                incoming = []
                lane.clock = Counter()
                def capture(q):
                    incoming.append({k:q[k] for k in ("c_menu","deck","score_only")})
                    return lane.score(q)
                job = dict(world,prefix=world["prefix"]+s["prefix"],open=True,search=True,
                           transition_limit=96,one_step=True,witness=True,detail=False,private_challenge=mode,
                           salt=917 if mode=="salt" else 129)
                replay,_,_ = worker.run(job,capture,lane.outer,lane.clock)
                row, = replay["rows"]
                log, = replay["search_log"]
                query, = incoming
                variants.append(({k:row[k] for k in ("board","full_menu","logits","native")},
                                 {k:v for k,v in log.items() if k!="generation_ns"},query))
            assert all(x==variants[0] for x in variants[1:])
            for scorer in scorers:
                checks = []
                for _,_,q in variants:
                    pp = scorer.encoder.prepare([c["end"] for c in q["c_menu"]],q["deck"])
                    with torch.inference_mode():
                        v, d = scorer.model(pp.batch,diagnostics=True)
                    checks.append((pp,v,d["q"],d["b"]))
                for checked in checks[1:]:
                    same_batch(checks[0][0],checked[0])
                    for a,b in zip(checks[0][1:],checked[1:],strict=True):
                        tensor_equal(a,b)
            details.append(dict(enc=case["case"]["enc"],seed=world["seed"],
                                candidates=len(variants[0][2]["c_menu"])))
    finally:
        worker.close()
    return dict(roots=details, perturbations=["unknown_order","battle_rng","search_salt"],
                candidate_count=sum(x["candidates"] for x in details))


def native_replay(p,lane,Worker,proof,models):
    from battle import force_replay
    panel, fingerprint = dev_panel(4)
    modes = {"old":(None,False), "bypass-T1":(TemporalScorer(models[1]),True),
             **{m.architecture:(TemporalScorer(m),False) for m in models}}
    records, timings = {}, {}
    w = Worker(lane.exe,True)
    try:
        for mode,(sc,bypass) in modes.items():
            start = perf_counter()
            output = [episode(e["job"],w,lane,sc,bypass,False) for e in panel]
            execution = perf_counter()-start
            start = perf_counter()
            check = force_replay(p,proof,[x[0] for x in output],[x[1] for x in output])
            for x,y in zip(output,check,strict=True):
                assert x[1]["settled"] == y["settled"] and x[1]["hash"] == y["hash"]
            rows = [x[2] for x in output]
            records[mode] = rows
            timings[mode] = dict(exec_seconds=execution,replay_seconds=perf_counter()-start,
                                 scored_menus=sum(x["score_queries"] for x in rows),
                                 scopes=len(rows), transitions=sum(x["transitions"] for x in rows))
            if mode!="old":
                assert [{k:v for k,v in r.items() if k!="generation_ns"} for r in rows] == [
                    {k:v for k,v in r.items() if k!="generation_ns"} for r in records["old"]], mode
    finally:
        w.close()
    return dict(panel=fingerprint, arms=timings, rows=records, all_equal=True,
                independent_replays=sum(a["scopes"] for a in timings.values()))


def run(skip_native=False):
    torch.set_num_threads(1)
    start = perf_counter()
    p,lane,Worker,proof = native_context()
    rules = semantics()
    cases = reviews()
    rules["v1_native_reference_checks"] = reference_checks.mechanics_and_draw(cases)
    models, weights = checks_and_weights(cases,lane)
    flow = dataflow(models,cases)
    print("native rule fixtures, actual menu scores and gradients passed",flush=True)
    data = production_sample()
    print("TEMP-2A stratified C",data["C"],flush=True)
    micro = measure(lane,*models)
    print("real menu benchmark",len(micro["shapes"]),flush=True)
    privacy = native_privacy(cases,lane,Worker,models) if not skip_native else None
    parity = native_replay(p,lane,Worker,proof,models) if not skip_native else None
    slot_names = list(FIELDS)
    native = ASSET/"engine-builds/rep12a1-v1/simulation/crates"
    refs = [native/"sts2-core/src"/f for f in ("hooks.rs","damage.rs","combat_loop.rs","monsters.rs")]
    refs += [native/"sts2-content/src/monsters"/f for f in ("act1_underdocks.rs","act1_overgrowth.rs","shared.rs")]
    save(OUT/("acceptance-preview.json" if skip_native else "acceptance.json"),
         dict(schema=SCHEMA, architecture_version=ARCH_VERSION, ruleset=FPS, base=BASE, torch=torch.__version__,
              dimensions=dict(condition_input=CONDITION_WIDTH, u=24, b=24, query=QUERY_INPUT, fusion=FUSE_INPUT,
                              final=FINAL_INPUT, heads=4,key=8,value=8,recurrent=40),
              field_order=slot_names, value_scales=dict(VALUES), rule_sha=[bind(x) for x in refs],
              rule_tests=rules, model=weights, dataflow=flow, production=data, performance=micro,
              collector=bind(lane.exe), independent_proof=bind(proof),
              privacy=privacy, native=parity, elapsed=perf_counter()-start))
    print("TEMP-1.1 passed",perf_counter()-start,flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--skip-native",action="store_true")
    run(cli.parse_args().skip_native)
