"""Temporary training loops with the historical sampler, FP32 loss and AdamW update."""
import ctypes,random,hashlib,pickle,time
from concurrent.futures import ThreadPoolExecutor
from perf_env import *
clock=time.perf_counter
def reset(path,device="cuda"):
    s=torch.load(path,map_location=device,weights_only=False)
    model=Value().to(device);model.load_state_dict(s["model"])
    opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=.001)
    opt.load_state_dict(s["optimizer"]);rng=random.Random();rng.setstate(s["rng"])
    return model,opt,rng,s
def source_batch(pool,rng):
    items=[];ys=[]
    for _ in range(96):
        f=rng.choice(pool);item,y=f.draw(rng);items.append(item);ys.append(y)
    return batch(items),ys
def cpu_tensors(raw):return [torch.from_numpy(x) for x in raw]
def hosts(pool,rng,count,prefetch):
    if not prefetch:
        for _ in range(count):yield source_batch(pool,rng)
        return
    with ThreadPoolExecutor(1) as executor:
        future=executor.submit(source_batch,pool,rng)
        for i in range(count):
            entry=future.result()
            if i+1<count:future=executor.submit(source_batch,pool,rng)
            yield entry
def update(model,opt,data,ys,device,async_copy=False):
    x=[a.to(device,non_blocking=async_copy) for a in cpu_tensors(data)]
    logits=model(*x)
    y=torch.tensor(ys,device=device,dtype=torch.float32)
    loss=F.binary_cross_entropy_with_logits(logits,y)
    opt.zero_grad();loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(),2);opt.step()
    return loss.detach()
def state(model,opt,rng,old,step,curves=None):
    return dict(model=model.state_dict(),optimizer=opt.state_dict(),rng=rng.getstate(),initial=old["initial"],
                step=step,arm="perf-only",curves=curves if curves is not None else old["curves"])
def mem():
    class Counters(ctypes.Structure):
        _fields_=[("cb",ctypes.c_uint32),("faults",ctypes.c_uint32)]+[(k,ctypes.c_size_t) for k in
            ["peak_ws","ws","peak_paged","paged","peak_np","np","pagefile","peak_pagefile","private"]]
    c=Counters();c.cb=ctypes.sizeof(c)
    fn=ctypes.windll.psapi.GetProcessMemoryInfo
    fn.argtypes=(ctypes.c_void_p,ctypes.POINTER(Counters),ctypes.c_uint32)
    ok=fn(ctypes.c_void_p(-1),ctypes.byref(c),c.cb)
    assert ok
    return dict(rss_mib=c.ws/2**20,private_mib=c.private/2**20,process_lifetime_peak_rss_mib=c.peak_ws/2**20)
def run_block(pool,panel,path,mode,tag,device="cuda",count=256):
    model,opt,rng,old=reset(path,device)
    if device=="cuda":torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
    before=mem();peak=before["rss_mib"];t=clock();losses=[]
    for i,(data,ys) in enumerate(hosts(pool,rng,count,mode=="prefetch")):
        l=update(model,opt,data,ys,device,mode in ("transfer","prefetch"))
        losses.append(l.item() if mode=="baseline" else l)
        if i%32==31:peak=max(peak,mem()["rss_mib"])
    if mode!="baseline":losses=torch.stack(losses).cpu().tolist()
    if device=="cuda":torch.cuda.synchronize()
    opt_s=clock()-t
    val=clock();_,_,bn,bc=predict_panel(model,panel,device);dev_s=clock()-val
    write=clock();step=old["step"]+count
    score=(bn+bc)/2
    row=dict(step=step,score=score,train_bce=float(np.mean(losses)),dev_natural_bce=bn,dev_group_cf_bce=bc)
    curve=old["curves"]+[row];s=state(model,opt,rng,old,step,curve)
    if score<min(x["score"] for x in old["curves"]):store_state(LOG/(tag+"-best.pt"),s)
    store_state(LOG/(tag+"-latest.pt"),s);save(LOG/(tag+"-curve.json"),curve)
    save_s=clock()-write
    total=clock()-t
    return dict(mode=mode,device=device,updates=count,opt_s=opt_s,dev_s=dev_s,save_s=save_s,total_s=total,
           opt_updates_s=count/opt_s,e2e_updates_s=count/total,mean_loss=row["train_bce"],dev_score=score,
           rng_digest=hashlib.sha256(pickle.dumps(rng.getstate())).hexdigest(),rss_before_mib=before["rss_mib"],
           rss_end_mib=mem()["rss_mib"],sampled_peak_rss_mib=max(peak,mem()["rss_mib"]),
           gpu_peak_alloc_mib=torch.cuda.max_memory_allocated()/2**20 if device=="cuda" else 0,
           gpu_reserved_mib=torch.cuda.max_memory_reserved()/2**20 if device=="cuda" else 0)
