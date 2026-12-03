"""Trace boundaries on the running CUDA stream without module-level synchronizations."""
import collections,inspect,textwrap,types
from bench import *
import compact
def pinned():
    d=read(frozen.OUT/"model-index.json")
    entries={**d["checkpoints"],"combat":d["combat"],"outside":d["outside"],"frozen_B":d["frozen_baseline"],"historical_C":d["retained_c_large"]}
    for item in entries.values():assets.verify(item)
    return {k:v["sha256"] for k,v in entries.items()}
def trace_forward(model,mark):
    code=textwrap.dedent(inspect.getsource(Value.forward))
    start=code.index("    def stamp(");end=code.index('    stamp("start")')
    code=code[:start]+"    stamp = measurement_boundary\n"+code[end:]
    scope=dict(Value.forward.__globals__,measurement_boundary=mark)
    exec(compile(code,"<REP-11C performance markers>","exec"),scope)
    model.forward=types.MethodType(scope["forward"],model)
def run(pool,panel,path):
    emit("frozen-before",pinned())
    model,opt,rng,old=reset(path)
    for _ in range(16):update(model,opt,*source_batch(pool,rng),"cuda").item()
    torch.cuda.synchronize()
    host=collections.defaultdict(list);stream=collections.defaultdict(list);all_events=[]
    tally=0.;native_unpack=compact.unpack_graph
    def unpack(blob):
        nonlocal tally
        t=clock();graph=native_unpack(blob);tally+=clock()-t;return graph
    compact.unpack_graph=unpack
    def mark(key):
        e=torch.cuda.Event(enable_timing=True);e.record()
        events.append((key,e,clock()))
    trace_forward(model,mark);start=clock()
    try:
        for _ in range(64):
            events=[];tally=0.;items=[];ys=[]
            t=clock()
            for j in range(96):
                w=rng.choice(pool);item,y=w.draw(rng);items.append(item);ys.append(y)
            draw=clock()-t;host["graph_decompression"].append(tally*1000)
            host["world_state_draw_cache_access_excl_decompression"].append((draw-tally)*1000)
            t=clock();a=cpu_tensors(batch(items));host["cpu_pack"].append((clock()-t)*1000)
            mark("begin_transfer");x=[v.to("cuda") for v in a];mark("h2d_inputs")
            logits=model(*x);mark("forward_return");y=torch.tensor(ys,device="cuda",dtype=torch.float32)
            mark("h2d_labels");loss=F.binary_cross_entropy_with_logits(logits,y);mark("bce")
            opt.zero_grad();loss.backward();mark("backward")
            torch.nn.utils.clip_grad_norm_(model.parameters(),2);mark("clip");opt.step();mark("adamw")
            loss.detach().item();mark("loss_read")
            all_events.append(events)
    finally:compact.unpack_graph=native_unpack
    torch.cuda.synchronize()
    elapsed=clock()-start
    for events in all_events:
        for (k0,e0,t0),(k1,e1,t1) in zip(events,events[1:]):
            host[k1].append((t1-t0)*1000);stream[k1].append(e0.elapsed_time(e1))
    def stats(d):
        return {k:dict(mean_ms=float(np.mean(v)),p50_ms=float(np.median(v)),p90_ms=float(np.quantile(v,.90))) for k,v in d.items()}
    emit("profile",dict(n=64,instrumented_seconds=elapsed,host=stats(host),cuda_stream_span=stats(stream),memory=mem(),
        cuda=torch.cuda.get_device_name(),torch=str(torch.__version__),tf32_matmul=torch.backends.cuda.matmul.allow_tf32,
        tf32_cudnn=torch.backends.cudnn.allow_tf32,precision=torch.get_float32_matmul_precision(),
        note="Stream event elapsed time includes launch gaps. The loss-read host interval includes implicit CPU waiting. CPU sub-timers have perf_counter overhead; no added per-module device barriers."))
    del model,opt
    b=run_block(pool,panel,path,"baseline","exclusive-baseline-first");emit("baseline",b)
    print("baseline",b,flush=True)
