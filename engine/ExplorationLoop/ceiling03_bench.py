"""Matched FP32 SpireNet timing on frozen, previously saved native public menus."""
from contextlib import contextmanager
import os
from statistics import mean, median
import sys
from time import perf_counter, time_ns

from ceiling0_sn_probe import library
from ceiling02_paths import CEILING0, DEPS, OUT, RAW, checked, pin, read, save


def dataset():
    from infer import parse_frame
    from spire.schema import H
    plan = []
    for row in read(CEILING0 / "sn-play-advisor9.json")["records"]:
        if not row["verified"]:
            continue
        episode = read(checked(row["physical"])[0])
        choices = episode["first"]["rows"]
        indices = [i for i,c in enumerate(choices) if c["combat"]][:10]
        public = []
        for local, i in enumerate(indices):
            frame = bytes.fromhex(episode["frames"][i])
            decoded = parse_frame(frame)
            assert decoded.is_obs and decoded.hdraw is None and decoded.header[H.N_TABLES] == 32
            previous = choices[i - 1]["row"] if local else -1
            public.append((frame, previous))
        if public:
            plan.append((row["physical"], indices, public))
    assert sum(len(public) for _, _, public in plan) >= 15
    return plan


@contextmanager
def profiling(module, model, sync):
    original = module.batch_to
    tensor = module.torch.Tensor
    original_cpu = tensor.cpu
    elapsed = {"host_to_device_ms": [], "device_to_host_ms": [], "forward_ms": [], "return_ms": 0.0}

    def move(*args, **kwargs):
        sync()
        begin = perf_counter()
        result = original(*args, **kwargs)
        sync()
        elapsed["host_to_device_ms"].append(1000 * (perf_counter() - begin))
        return result

    def start(*_):
        sync()
        if elapsed["forward_ms"]:
            elapsed["device_to_host_ms"].append(elapsed["return_ms"])
        elapsed["return_ms"] = 0.0
        elapsed["started"] = perf_counter()

    def finish(*_):
        sync()
        elapsed["forward_ms"].append(1000 * (perf_counter() - elapsed.pop("started")))

    def back(value, *args, **kwargs):
        if value.device.type == "cpu":
            return original_cpu(value, *args, **kwargs)
        sync()
        begin = perf_counter()
        result = original_cpu(value, *args, **kwargs)
        sync()
        elapsed["return_ms"] += 1000 * (perf_counter() - begin)
        return result

    before = model.net.register_forward_pre_hook(start)
    after = model.net.register_forward_hook(finish)
    module.batch_to = move
    tensor.cpu = back
    try:
        yield elapsed
    finally:
        module.batch_to = original
        tensor.cpu = original_cpu
        before.remove()
        after.remove()
        if elapsed["forward_ms"]:
            elapsed["device_to_host_ms"].append(elapsed.pop("return_ms"))


def scores(advisor, model, plan, retain):
    engine = advisor.from_loaded_model(model, ux_guard=False, allow_auto_switch=False)
    data = []
    for group, (_, indices, frames) in enumerate(plan):
        for step, ((frame, prev), original_index) in enumerate(zip(frames, indices, strict=True)):
            start = perf_counter()
            response = engine.infer(req_id=step, game=f"fixed-{group}", frame_bytes=frame, prev_action=prev)
            wall = 1000 * (perf_counter() - start)
            assert response["ok"] and not response["ux_guard_enabled"] and not response["character_mismatch"]
            result = {"episode": group, "menu": original_index, "end_to_end_ms": wall,
                      "encode_ms": response["encode_ms"], "infer_ms": response["infer_ms"],
                      "row": response["actions"][0]["row"]}
            if retain:
                result["scores"] = [[a[key] for key in ("row", "logit", "prob", "banned")]
                                    for a in sorted(response["actions"], key=lambda a: a["row"])]
            data.append(result)
    return data


def compare(ref, newer):
    errors = {"logit": [], "probability": []}
    flips, masks = [], []
    for a,b in zip(ref, newer, strict=True):
        assert (a["episode"], a["menu"]) == (b["episode"], b["menu"])
        if a["row"] != b["row"]:
            flips.append({"episode": a["episode"], "menu": a["menu"], "reference": a["row"], "changed": b["row"]})
        for p,q in zip(a["scores"], b["scores"], strict=True):
            assert p[0] == q[0]
            errors["logit"].append(abs(p[1] - q[1]))
            errors["probability"].append(abs(p[2] - q[2]))
            if p[3] != q[3]:
                masks.append((a["episode"], a["menu"], p[0]))
    return {"maximum_absolute_error": {k: max(x) for k,x in errors.items()}, "tested_action_rows": len(errors["logit"]),
            "changed_greedy": flips, "changed_legal_mask": masks}


def run():
    torch, advisor, load_model = library()
    import infer as official
    weights = read(CEILING0 / "weights-v2.2.json")
    plan = dataset()
    folder = RAW / "public-cost" / str(time_ns())
    folder.mkdir(parents=True)
    sample = [{"asset": asset, "menus": indices} for asset, indices, _ in plan]
    torch.set_float32_matmul_precision("highest")
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    # Official CUDA normally autocasts when available. This research-only timing process measures explicit FP32.
    official._bf16_autocast_enabled = lambda _device: False
    multithread = min(os.cpu_count() or 4, 4)
    configs = [("cpu-1", "cpu", 1), (f"cpu-{multithread}", "cpu", multithread), ("gpu-fp32", "cuda", 1)]
    result_path = OUT / ("cost-cuda.json" if sys.argv[1:] == ["--matched-cuda"] else "cost.json")
    if sys.argv[1:] == ["--gpu"]:
        configs = [item for item in configs if item[1] == "cuda"]
    results = read(result_path)["device_results"] if result_path.exists() else {}
    reference = read(checked(results["cpu-1"]["ledger"])[0]) if "cpu-1" in results else None
    for tag, device, threads in configs:
        if device == "cuda" and not torch.cuda.is_available():
            results[tag] = {"status": "cuda_unavailable"}
            continue
        if results.get(tag, {}).get("status") == "completed":
            continue
        torch.set_num_threads(threads)
        started = perf_counter()
        model = load_model(checked(weights)[0], device=torch.device(device), vocab_dir=DEPS / "advisor-v1.7.4/vocab")
        assert model.expected_n_tables == 32 and next(model.net.parameters()).dtype == torch.float32
        loading_ms = 1000 * (perf_counter() - started)
        warmup = [(a, b[:2], c[:2]) for a,b,c in plan[:1]]
        scores(advisor, model, warmup, False)
        measured = scores(advisor, model, plan, True)
        sync = torch.cuda.synchronize if device == "cuda" else lambda: None
        with profiling(official, model, sync) as cost:
            profiled = scores(advisor, model, plan, False)
        assert len(cost["forward_ms"]) == len(profiled) == len(cost["host_to_device_ms"])
        for entry, h2d, net, d2h, prof in zip(measured, cost["host_to_device_ms"], cost["forward_ms"], cost["device_to_host_ms"], profiled, strict=True):
            entry.update(host_to_device_ms=h2d, forward_ms=net, device_to_host_ms=d2h,
                         infer_misc_ms=max(0., prof["infer_ms"] - h2d - net - d2h))
        fields = ("end_to_end_ms", "encode_ms", "infer_ms", "host_to_device_ms", "forward_ms", "device_to_host_ms", "infer_misc_ms")
        means = {k: {"mean": mean(x[k] for x in measured), "median": median(x[k] for x in measured)} for k in fields}
        path = folder / f"{tag}.json.gz"
        save(path, measured)
        if reference is None:
            reference = measured
        results[tag] = {"status": "completed", "threads": threads, "torch_build": torch.__version__,
                        "model_load_ms": loading_ms, "menus": len(measured),
                        "timing_ms": means, "comparison": compare(reference, measured), "ledger": pin(path),
                        "peak_cuda_mb": torch.cuda.max_memory_allocated() / (2**20) if device == "cuda" else None}
        save(result_path, {"weights": weights, "precision": "FP32/TF32 disabled", "sample": sample,
                           "device_results": results})
    save(result_path, {"weights": weights, "precision": "FP32/TF32 disabled", "sample": sample,
                       "torch_build": torch.__version__, "device_results": results})


if __name__ == "__main__":
    run()
