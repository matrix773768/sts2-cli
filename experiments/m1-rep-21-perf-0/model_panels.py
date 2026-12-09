"""Exercise the existing public encoders, relabeler and learner with isolated output."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
import gzip
import json
from time import perf_counter, process_time, time

import numpy as np
import torch

from worker import BS, OP, OV, OUTPUT, distribution, open_pin, read, save


def meter(counter, name, function):
    @wraps(function)
    def timed(*args, **kwargs):
        tick = perf_counter()
        result = function(*args, **kwargs)
        counter[name] += perf_counter()-tick
        counter[name + "_calls"] += 1
        return result
    return timed


def relabel(device, limit, manifest):
    import op_features
    import ov_labels
    from bv_features import Codec
    from op_features import ProgressBV
    from op_labels import FROZEN_FIELDS
    from ov_features import query_lock

    start = perf_counter()
    sources = {r["spec"]["seed"]:r for r in read(OV / "production-train.json")["pins"]}
    legacy = read(OV / "labels-train.json")
    baseline = read(OP / "labels-train.json")
    assert tuple(map(tuple,legacy["query_panel"])) == query_lock()
    shards = [r["shard"] for r in manifest["relabel"]][:limit or None]
    ov_labels.BV_BATCH = 192 if device == "cuda" else 96
    bv = ProgressBV(device)
    phases = Counter()
    volume = Counter()
    read_phases = Counter()
    batches = []
    micro_states = []
    events = []
    startup_s = perf_counter()-start
    for name in ("add_build", "add_query", "arrays"):
        setattr(Codec, name, meter(phases, "codec_" + name, getattr(Codec, name)))
    for name in ("encode_build", "encode_resources", "score_queries"):
        method = meter(phases,"model_" + name,getattr(bv.model,name))
        if device == "cuda":
            def on_stream(*args, operation=name, measured=method):
                first,last = torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
                first.record()
                output = measured(*args)
                last.record()
                events.append((operation,first,last))
                return output
            method = on_stream
        setattr(bv.model, name, method)
    attention = {}

    def begin_attention(*_):
        if device == "cuda":
            attention["start"] = torch.cuda.Event(enable_timing=True)
            attention["start"].record()
        attention["host"] = perf_counter()

    def end_attention(*_):
        phases["self_attention_host"] += perf_counter()-attention["host"]
        if device == "cuda":
            stop = torch.cuda.Event(enable_timing=True)
            stop.record()
            events.append(("self_attention",attention["start"],stop))

    bv.model.qkv.register_forward_pre_hook(begin_attention)
    bv.model.norm.register_forward_hook(end_attention)
    for name in ("candidate_input", "target_vector", "compressed_graph"):
        setattr(ov_labels, name, meter(phases, name, getattr(ov_labels,name)))
    count_keys = meter(phases, "bv_keys", op_features.slug)
    full_states, builds = set(), set()

    def track_keys(value):
        key = count_keys(value)
        (full_states if isinstance(value,dict) else builds).add(key)
        return key

    op_features.slug = track_keys
    ov_labels.FeatureRows.state = meter(phases, "state_index", ov_labels.FeatureRows.state)
    original_score = bv.score_states
    original_many = bv.many

    def score(states):
        if states:
            micro_states.extend(states[:max(0,192-len(micro_states))])
            batches.append(len(states))
            volume["neural_query_rows"] += 10*len(states)
            volume["full_hp_rows"] += 5*sum(s["hp"] == s["max"] for s in states)
        return original_score(states)

    def many(states):
        volume["requested_states"] += len(states)
        return original_many(states)

    bv.score_states = meter(phases,"score",score)
    bv.many = meter(phases,"many",many)
    shard_stats = []

    def load(item):
        rows = []
        for seed in item["worlds"]:
            receipt = sources[seed]
            path = meter(read_phases,"source_hash",open_pin)(receipt["file"])
            payload = meter(read_phases,"source_bytes",path.read_bytes)()
            if path.suffix == ".gz":
                payload = meter(read_phases,"source_decompress",gzip.decompress)(payload)
            data = meter(read_phases,"source_json",json.loads)(payload)
            assert data["spec"] == receipt["spec"] and data["verified"] and data["result"]["arm"] == "B2-NBC"
            rows.append(data)
        return rows

    began = perf_counter()
    with ThreadPoolExecutor(max_workers=1) as prefetch:
        pending = prefetch.submit(load, legacy["index"][shards[0]])
        for i, shard in enumerate(shards):
            tick = perf_counter()
            item = legacy["index"][shard]
            rows = meter(phases,"source_wait",pending.result)()
            if i+1 < len(shards):
                pending = prefetch.submit(load, legacy["index"][shards[i+1]])
            arrays, meta, stats = meter(phases,"labels",ov_labels.label)(rows,bv,"train")
            check = perf_counter()
            with np.load(open_pin(item["tensors"]),allow_pickle=False) as old:
                for key in FROZEN_FIELDS:
                    assert np.array_equal(arrays[key],old[key]), (shard,key)
            with np.load(open_pin(baseline["index"][shard]["tensors"]),allow_pickle=False) as expected:
                max_error = {k:float(np.max(np.abs(arrays[k]-expected[k]))) for k in ("state", "bv")}
                for k in max_error:
                    np.testing.assert_allclose(arrays[k],expected[k],rtol=2e-5,atol=2e-4,err_msg=f"{shard}/{k}")
            assert len(meta) == item["rows"] and (arrays["bv"][:,:4,:,3] == 0).all()
            phases["verify"] += perf_counter()-check
            name = OUTPUT / f"relabel-{shard:05d}.npz"
            meter(phases,"store",ov_labels.store_arrays)(name, arrays)
            shard_stats.append(dict(shard=shard, seconds=perf_counter()-tick, worlds=len(rows),
                rows=len(meta), states=len(arrays["state"]), max_error=max_error, stats=stats, bytes=name.stat().st_size))
            print("RELABEL", shard, len(meta), round(perf_counter()-tick,2), flush=True)
    wall = perf_counter()-began
    stream = Counter()
    for name,start,end in events:
        stream[name] += start.elapsed_time(end)/1000
    main_phases = dict(phases)
    model_wall = bv.native_model_s
    batch_scan = []
    reference = original_score(micro_states)
    for size in (1,16,64,192):
        for repeat in range(2):
            tick = perf_counter()
            sample = [output for i in range(0,len(micro_states),size) for output in original_score(micro_states[i:i+size])]
            elapsed = perf_counter()-tick
            for got,expected in zip(sample,reference,strict=True):
                for a,b in zip(got,expected,strict=True):
                    np.testing.assert_allclose(a,b,rtol=2e-5,atol=2e-4)
            batch_scan.append(dict(size=size,repeat=repeat,states=len(sample),seconds=elapsed))
    save(OUTPUT / "result.json", dict(panel="relabel", device=device, wall_s=wall,
        setup_s=startup_s, shards=shard_stats, phases=main_phases, prefetch_phases=read_phases,
        volume=volume | {"distinct_full_states":len(full_states),"distinct_entity_builds":len(builds)},
        batch=distribution(batches), cache_hits=bv.hits, cache_misses=bv.misses,
        synchronized_model_and_readout_s=model_wall, model_gpu_stream_s=stream,batch_scan=batch_scan,torch=torch.__version__))


def menus(limit, manifest):
    from op_features import Online, ProgressBV
    from ov_features import CONSTRUCTION_KEYS, root_floor
    from ov_infer import ResearchPredictor

    wanted = limit or 128
    matches = []
    refs = dict.fromkeys(row["source"]["path"] for row in manifest["run"])
    pins = {row["source"]["path"]:row["source"] for row in manifest["run"]}
    for path in refs:
        for record in read(open_pin(pins[path])):
            world = record["arms"]["Official"]["world"]
            for row in world["rows"]:
                options = row["ov"].get("candidates", ())
                if row["ov"]["kind"] != "route" or len(options)<2:
                    continue
                public = {k:row["ov_pre"][k] for k in (*CONSTRUCTION_KEYS,"phase","floor","moves","pos")}
                nodes = world["maps"][row["pre"]["map"]]
                total, = {pos[1] for pos,room,_ in nodes if room == "Boss"}
                args = (public,nodes,options,"route",0,root_floor({"ov_pre":public}),total)
                matches.append((record["seed"],row["step"],args,row["ov"]["base"]))
                if len(matches)==wanted:
                    break
            if len(matches)==wanted:
                break
        if len(matches)==wanted:
            break
    assert len(matches)==wanted
    old = ResearchPredictor()
    old_times = Counter()
    old.bv.many = meter(old_times,"BV_s",old.bv.many)
    models = {"OV1":old, **{k:Online(k,ProgressBV("cpu",cache_limit=4096)) for k in ("Direct","Growth")}}
    rows = []
    for i,(seed,step,args,base) in enumerate(matches):
        names = tuple(models)
        for name in names[i%3:] + names[:i%3]:
            model = models[name]
            if name != "OV1":
                model.bv.cache.clear()
            results = []
            for mode in ("cold", "warm"):
                tick = perf_counter()
                old_times.clear()
                scores = model.score(*args)
                elapsed = perf_counter()-tick
                timing = (dict(BV_s=old_times["BV_s"],OV_and_public_s=elapsed-old_times["BV_s"]) if name == "OV1" else model.timing)
                results.append(scores)
                action = max(scores,key=lambda r:(r["real_boss_win"],r["id"]==base,-r["id"]))["id"]
                rows.append(dict(seed=seed, step=step, arm=name, mode=mode, candidates=len(scores), choice=action,
                                 seconds=elapsed, timing=timing, scores=scores))
            assert results[0] == results[1], (seed,step,name)
    save(OUTPUT / "result.json",dict(panel="menus", menus=wanted, verified=True, projection="archived native", rows=rows))


def learn(device, limit, manifest):
    import op_model
    import op_train
    import bs_train
    from bs_data import Pack, Sampler, panel as bv_panel, train_rows
    from bs_model import losses as bv_loss, model as bv_model
    from op_model import OVProgress, Panel, losses, totals

    steps = limit or 512
    now = perf_counter()
    frozen_read = op_model.read

    def read_slice(path):
        value = frozen_read(path)
        if path.name in {"labels-train.json", "labels-dev.json"}:
            role = path.stem.split("-")[-1]
            indices = manifest["learn"][f"OV64_{role}_shards"]
            return value | {"index":[value["index"][i] for i in indices]}
        return value

    op_model.read = read_slice
    train, dev = (Panel(role,device) for role in ("train","dev"))
    ov_setup = perf_counter()-now
    config = read(OP / "training-freeze.json")
    initial = OVProgress(train.build_dim)
    initial.load_state_dict(torch.load(open_pin(config["initial"]),weights_only=True,map_location="cpu")["weights"])
    ov_net = initial.to(device)
    ov_opt = op_train.optimizers({"Growth":ov_net})["Growth"]
    ov_rng = op_train.sampling(train)

    def ov_batch(ix):
        inputs, target = train.inputs(ix), train.targets(ix)
        return inputs, target

    def ov_loss(output, target):
        principal, auxiliary, _ = losses(*totals(output,target))
        return principal+auxiliary

    ov = updates(ov_net,ov_opt,lambda:ov_rng.pick(128),ov_batch,ov_loss,device,steps)
    tick = perf_counter()
    dev_result = op_train.assess({"Growth":ov_net},dev,torch.arange(dev.rows,device=device))
    ov.update(setup_s=ov_setup, rows=train.rows, dev_rows=dev.rows, dev_s=perf_counter()-tick, development=dev_result)
    ov["checkpoint"] = checkpoint(ov_net,ov_opt,ov_rng.random.get_state())
    ov["peak_cuda_mb"] = torch.cuda.max_memory_allocated()/2**20 if device=="cuda" else None
    del train, dev, ov_net, initial, ov_opt, ov_rng
    if device == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()

    tick = perf_counter()
    pack = Pack(train_rows(probe=True),device)
    bv_setup = perf_counter()-tick
    best = read(BS / "model-sealed.json")["best"]["BV64-PROGRESS"]["file"]
    state = torch.load(open_pin(best),weights_only=True,map_location="cpu")["weights"]
    net = bv_model("BV64-PROGRESS",state,device)
    opt = bs_train.optimizer(net)
    rng = Sampler(pack,manifest["learn"]["seed"])

    def bv_batch(ix):
        build,query,target = pack.batch(ix)
        return (build,query),target

    bv = updates(net,opt,lambda:rng.take(128),bv_batch,lambda out,y:bv_loss(out,y)[0],device,steps)
    tick = perf_counter()
    bv_dev = bv_panel("dev",device)
    dev_setup = perf_counter()-tick
    tick = perf_counter()
    dev_indices = torch.arange(len(bv_dev.expected),device=device)
    bv_measure = bs_train.measure(net,bv_dev,dev_indices)
    bv.update(setup_s=bv_setup, inventory=pack.stats, dev_rows=len(dev_indices),
              dev_setup_s=dev_setup, dev_s=perf_counter()-tick, development=bv_measure)
    bv["checkpoint"] = checkpoint(net,opt,rng.rng.bit_generator.state)
    bv["peak_cuda_mb"] = torch.cuda.max_memory_allocated()/2**20 if device=="cuda" else None
    save(OUTPUT / "result.json",dict(panel="learn",device=device,torch=torch.__version__,
        wall_s=perf_counter()-now,OV64=ov,BV64=bv))


def checkpoint(net,opt,sampler):
    from tempfile import TemporaryFile
    device = next(net.parameters()).device
    with TemporaryFile(dir=OUTPUT) as stream:
        tick = perf_counter()
        torch.save(dict(weights=net.state_dict(),optimizer=opt.state_dict(),sampler=sampler,
                        torch_rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state() if device.type=="cuda" else None),stream)
        stream.flush()
        written = perf_counter()-tick
        size = stream.tell()
        tick = perf_counter()
        stream.seek(0)
        restored = torch.load(stream,map_location="cpu",weights_only=True)
        loaded = perf_counter()-tick
        assert set(restored["weights"]) == set(net.state_dict()) and len(restored["optimizer"]["state"]) > 0
    return dict(bytes=size,write_s=written,load_s=loaded)


def updates(net,opt,sample,batch,objective,device,steps):
    def iterations(n,instrument):
        gpu = instrument and device == "cuda"
        host = Counter()
        events = []
        latencies = []
        def apply(name,function,*args):
            if not instrument:
                return function(*args)
            if gpu:
                start,end = torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
                start.record()
            tick = perf_counter()
            value = function(*args)
            host[name] += perf_counter()-tick
            if gpu:
                end.record()
                events.append((name,start,end))
            return value

        cpu = process_time()
        execution_start = time()
        begin = perf_counter()
        for _ in range(n):
            tick = perf_counter()
            indices = meter(host,"sample",sample)() if instrument else sample()
            ix = apply("index_to_device", lambda x:torch.as_tensor(x,device=device),indices)
            args,target = apply("batch",batch,ix)
            opt.zero_grad(set_to_none=True)
            output = apply("forward",net,*args)
            loss = apply("loss",objective,output,target)
            apply("backward",loss.backward)
            apply("clip",lambda:torch.nn.utils.clip_grad_norm_(net.parameters(),2.,foreach=True))
            apply("adamw",opt.step)
            latencies.append(perf_counter()-tick)
        if device == "cuda":
            torch.cuda.synchronize()
        wall = perf_counter()-begin
        execution_stop = time()
        assert torch.isfinite(loss).item()
        gpu_stream = Counter()
        for key,start,end in events:
            gpu_stream[key] += start.elapsed_time(end)/1000
        return dict(steps=n,wall_s=wall,cpu_s=process_time()-cpu, execution_epoch=[execution_start,execution_stop],
                    host_s=host,gpu_stream_s=gpu_stream,
                    enqueue_latency_s=distribution(latencies),loss=float(loss.detach()))

    warm = iterations(16,False)
    base = iterations(steps,False)
    detailed = iterations(min(steps,128),True)
    return dict(warmup=warm,baseline=base,detailed=detailed)


def run(panel,limit,device,manifest):
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.manual_seed(manifest["learn"]["seed"])
    if panel == "menus":
        menus(limit,manifest)
    elif panel == "relabel":
        relabel(device,limit,manifest)
    elif panel == "learn":
        learn(device,limit,manifest)
    else:
        from audit import audit
        audit(manifest,limit or 12)
