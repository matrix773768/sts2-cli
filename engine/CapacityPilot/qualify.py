"""Verify cross-stage evidence and extract physical deployment witnesses."""
import numpy as np
import torch

from capacity_paths import ASSET, OUT, read, save, sha
from model import ARMS, MODULES, load_deploy
from optimize import stats, tensor_digest


def pinned_payload(pin):
    path = ASSET/pin["path"]
    if sha(path) != pin["sha256"]:
        raise ValueError(f"Evidence digest changed: {path}")
    return read(path)


def all_order(score):
    return sorted(range(len(score)),key=score.__getitem__,reverse=True)


def eligible_argmax(score, facts):
    return next(i for i in all_order(score)
                if not facts["terminal"][i] or score[i]>0
                or all(t and value<=0 for t,value in zip(facts["terminal"],score,strict=True)))


def initial_weights():
    from deploy import assets
    assets()
    pins = read(OUT/"fixed-menus.json")["deployment"]
    models = {a:load_deploy(ASSET/p["path"],p["sha256"])[0].state_dict() for a,p in pins.items()}
    w160, deep = models["W160"], models["W160-DEPTH"]
    assert all(torch.equal(t,deep[k]) for k,t in w160.items())
    assert all(torch.equal(t["ids.weight"],models["W40"]["ids.weight"]) for t in models.values())
    for module in MODULES:
        suffix = f"{module}.3.branch"
        assert deep[f"{suffix}.0.weight"].std() > 0
        assert not torch.count_nonzero(deep[f"{suffix}.2.weight"])
        assert not torch.count_nonzero(deep[f"{suffix}.2.bias"])
    return dict(embedding_matches=4, shared_W160_tensors=len(w160), zero_outputs=list(MODULES),
                W160_score_sha256=pins["W160"]["sha256"], depth_score_sha256=pins["W160-DEPTH"]["sha256"])


def ranks():
    fixed = read(OUT/"fixed-menus.json")
    raw = pinned_payload(fixed["raw"])
    matrix = raw["scores"]
    menus = raw["menus"]
    counts = {}
    for device, models in matrix.items():
        counts[device] = {}
        for arm, rows in models.items():
            base = models["W40"]
            all_rank = sum(all_order(a)!=all_order(b) for a,b in zip(rows,base,strict=True))
            count = dict(full_rank_changes=all_rank)
            if device == "cuda-fp32":
                cpu = matrix["cpu-fp32"][arm]
                count["same_arm_cpu_gpu_argmax_changes"] = sum(
                    eligible_argmax(a,f)!=eligible_argmax(b,f) for a,b,f in zip(rows,cpu,menus,strict=True))
            counts[device][arm] = count
    return counts


def physical_witnesses():
    archive = read(OUT/"native.json")
    by_id = archive["results"]
    counts = {}
    baseline = pinned_payload(by_id["init-4-W40"]["raw"])
    verified = 0
    for lanes, state in ((1,"init"),(4,"init"),(4,"trained-B")):
        for arm in ARMS:
            label = f"{state}-{lanes}-{arm}"
            value = by_id[label]
            records = pinned_payload(value["raw"])
            assert len(records) == 24 and all(r["proof"] for r in records)
            actions_equal = sum(a["actions"]==b["actions"] for a,b in zip(baseline,records,strict=True))
            if state == "init":
                assert actions_equal == value["initial_shared_work"] == 24
            verified += len(records)
            counts[label] = dict(battles=len(records),actions_equal=actions_equal,witness=None)
            if state != "trained-B":
                continue
            for old,new in zip(baseline,records,strict=True):
                witness = None
                for m,n in zip(old["menus"],new["menus"]):
                    if (m["step"],m["paths"]) != (n["step"],n["paths"]):
                        break
                    if not (m["deployed"] and n["deployed"]) or m["index"]==n["index"]:
                        continue
                    start = m["step"]
                    prior, alternative = m["paths"][m["index"]],n["paths"][n["index"]]
                    if old["actions"][:start] != new["actions"][:start]:
                        break
                    assert [x[1] for x in old["actions"][start:start+len(prior)]] == prior
                    assert [x[1] for x in new["actions"][start:start+len(alternative)]] == alternative
                    witness = dict(room=old["room"],encounter=old["encounter"],seed=old["seed"],step=start,
                                   reference=prior, alternative=alternative, old_scores=m["scores"], new_scores=n["scores"],
                                   indexes=[m["index"],n["index"]], old_terminal_HP=old["hp"],new_terminal_HP=new["hp"],
                                   old_proof=old["proof"],new_proof=new["proof"])
                    break
                if witness:
                    counts[label]["witness"] = witness
                    break
            assert counts[label]["witness"] is not None, label
    return dict(battles_verified=verified, per_run=counts)


def diagnostics():
    plan = read(OUT/"training-plan.json")
    path = ASSET/plan["raw"]["path"]
    assert sha(path)==plan["raw"]["sha256"]
    with np.load(path,allow_pickle=False) as array:
        assert array["indices"].shape==(plan["dose"],160)
        assert tensor_digest(array["indices"])==plan["batch_sha256"]
        assert tensor_digest(array["monitor"])==plan["panel_sha256"]
    output = {}
    for arm,cfg in plan["matrix"]:
        key = f"{arm}-{cfg}"
        result = read(OUT/"optimization"/f"{key}.json")
        assert result["updates"]==plan["dose"] and result["batch_sha256"]==plan["batch_sha256"]
        assert result["recovery"]["optimizer_replay"]
        assert result["deployment"]["cpu_gpu_max_error_HP"]<=.001
        last = result["curve"][-1]
        output[key] = dict(recovery_panel_rms_HP=result["recovery"]["replay_panel_rms_HP"],
                           compute_update_relative={m:last["modules"][m]["relative"] for m in (*MODULES,"head")},
                           embed_update_relative=last["modules"]["ids"]["relative"])
        if arm!="W40":
            assert all(last["post_repr"][name]["duplicate_representation_rms"]>1e-6 for name in MODULES)
        if arm=="W160-DEPTH":
            first,second=result["curve"][:2]
            for name in MODULES:
                assert first["pre_repr"][name]["residual_rms"] == 0.
                assert first["gradients"][f"{name}.residual.0"] == 0.
                assert first["gradients"][f"{name}.residual.2"] > 0.
                assert second["gradients"][f"{name}.residual.0"] > 0.
                assert last["post_repr"][name]["residual_rms"] > 0.
    return output


def resources():
    out = {}
    for path in sorted((OUT/"jobs").glob("*.json")):
        job = read(path)
        samples = job["samples"]
        utilization = []
        for a,b in zip(samples,samples[1:]):
            if a["system_cpu"] and b["system_cpu"]:
                delta = [x-y for x,y in zip(b["system_cpu"],a["system_cpu"],strict=True)]
                if delta[1] > 0:
                    utilization.append((1-delta[0]/delta[1])*100)
        gpu = [r["gpus"][0] for r in samples if r["gpus"]]
        ram = [r["ram_mb"] for r in samples if r["ram_mb"] is not None]
        out[path.stem] = dict(stage=job["args"], exit=job["exit"], wall_s=job["stop"]-job["start"],
            process_tree_cpu_s=job["cpu"], process_tree_peak_MiB=job["peak_mb"],
            system_cpu_pct=stats(utilization) if utilization else None,
            minimum_available_ram_MiB=min(ram) if ram else None,
            gpu_utilization_pct=stats([r["utilization_pct"] for r in gpu]) if gpu else None,
            gpu_peak_used_MiB=max((r["used_mb"] for r in gpu),default=None),
            active_after=job["active_after"])
    return out


def main():
    result = dict(initial_weights=initial_weights(), ranks=ranks(), native=physical_witnesses(),
                  updates=diagnostics(), resources=resources())
    save(OUT/"qualification.json",result)
    print("Qualification:",result["native"]["battles_verified"],"independently replayed battles")


if __name__=="__main__":
    main()
