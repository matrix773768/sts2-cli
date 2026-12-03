"""A short activity trace separates busy CUDA operations from stream launch gaps."""
from bench import *
def capture(pool,path):
    from backends import measure,backend
    from variants import probe,equivalent
    panel=historical_panel()
    checks=read(OUT/"deterministic-equivalence.json")
    # Time the fastest transfer-only candidate which passed both predeclared tests.
    inputs=[k.split("/")[0] for k,v in checks.items() if k.endswith("/original") and k!="baseline/original" and v["accepted"] and v["resume"]["accepted"]]
    if inputs:
        rows=[]
        for i,mode in enumerate([inputs[0],"baseline",inputs[0]]):
            if time.time()>DEADLINE-112:break
            rows.append(measure(pool,panel,path,mode,"original",f"qualified-{i}"));emit("qualified-timing",rows)
    model,opt,rng,_=reset(path)
    for _ in range(8):update(model,opt,*source_batch(pool,rng),"cuda").item()
    try:
        from torch.profiler import profile,ProfilerActivity
        with profile(activities=[ProfilerActivity.CPU,ProfilerActivity.CUDA]) as p:
            for _ in range(6):update(model,opt,*source_batch(pool,rng),"cuda").item()
        ev=p.events()
        cuda=[e for e in ev if str(e.device_type).endswith("CUDA")]
        intervals=sorted((e.time_range.start,e.time_range.end) for e in cuda)
        merged=[]
        for a,b in intervals:
            if merged and a<merged[-1][1]:merged[-1][1]=max(merged[-1][1],b)
            else:merged.append([a,b])
        apis={}
        for e in ev:
            if str(e.device_type).endswith("CPU") and (e.name.startswith("cuda") or e.name.startswith("cuLaunch")):
                apis[e.name]=apis.get(e.name,0.)+e.cpu_time_total/6000
        emit("kernel-trace",dict(steps=6,device_events=len(cuda),busy_union_ms_per_update=sum(b-a for a,b in merged)/6000,
            cuda_event_sum_ms_per_update=sum(b-a for a,b in intervals)/6000,host_api_ms_per_update=apis,
            trace_context="CPU+CUDA activity trace under deterministic control backend settings; separate from throughput."))
    except (RuntimeError,AssertionError) as e:emit("kernel-trace",dict(error=str(e)))
