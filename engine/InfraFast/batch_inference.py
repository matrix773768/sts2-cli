"""Offline cross-request FP32 batching, including host packing, H2D, synchronization and readback."""
from host import HERE,REPO,OUT
import sys,os,subprocess,statistics,time,json
from pathlib import Path
RAW=REPO.parent/"sts2-assets/experiment-logs/infra-fast-0"
def capture():
    sys.path.insert(0,str(HERE.parent/"BoundaryProbe"))
    import panels as p
    sc=p.value();judge=p.Judge(sc,0);rows=[];current=[]
    old=sc.model.forward
    def forward(table,idx,groups):
        pred=old(table,idx,groups)
        unique,inv=p.torch.unique(p.torch.cat((p.torch.zeros(1,dtype=idx.dtype),idx.flatten())),sorted=True,return_inverse=True)
        current.append((table[unique.long()].clone(),inv[1:].reshape(idx.shape).int(),groups,pred.clone()))
        return pred
    sc.model.forward=forward
    def callback(q):
        current.clear();ans=judge(q)
        if current and len(rows)<192:
            opts=[o["end"] for o in q["c_menu"]]
            rows.append((current[0],[b["hp"] for b in opts],[bool(b.get("terminal")) for b in opts],ans))
        return ans
    jobs=[p.full(i,infer=True,extended=True,search=True,open=True,transition_limit=32) for i in range(4290300000,4290300008)]
    p.sim(jobs,p.BASE_EXE,p.native.scorer(),callback)
    RAW.mkdir(exist_ok=True,parents=True);p.torch.save(rows,RAW/"C-requests.pt")
def test():
    import ast,torch,hashlib
    # This CUDA environment has Torch only. Compile the exact frozen model class from source.
    source=(HERE.parent/"CombatValue/train.py").read_text(encoding="utf8")
    cls=next(n for n in ast.parse(source).body if isinstance(n,ast.ClassDef) and n.name=="Value")
    scope={"torch":torch,"nn":torch.nn}
    exec(compile(ast.Module(body=[cls],type_ignores=[]),"frozen_Value","exec"),scope)
    pin=json.loads((REPO/"experiments/m1-rep-12c/formal-seal.json").read_bytes())["frozen"]["old_value"]
    weight=REPO.parent/"sts2-assets"/pin["path"]
    assert hashlib.sha256(weight.read_bytes()).hexdigest()==pin["sha256"]
    torch.set_num_threads(1);torch.set_float32_matmul_precision("highest")
    torch.backends.cuda.matmul.allow_tf32=False
    data=torch.load(RAW/"C-requests.pt",weights_only=False)
    result={}
    with torch.inference_mode():
        reverse=os.environ.get("FAST_BATCH_REVERSE")=="1"
        for device in (["cuda","cpu"] if reverse else ["cpu","cuda"]):
            net=scope["Value"]()
            net.load_state_dict(torch.load(weight,map_location="cpu",weights_only=False)["model"])
            net=net.to(device).eval()
            for width in ([16,8,4,2,1] if reverse else [1,2,4,8,16]):
                rows=[];errors=[];flips=0;directions=0;comparisons=0;flagged=0;unflagged_flips=0
                batches=[data[i:i+width] for i in range(0,len(data),width)]
                for rep in range(5):
                    start=time.perf_counter()
                    for batch in batches:
                        width2=max(t[0][1].shape[1] for t in batch)
                        tables=[];arrays=[];offset=0
                        for (tab,idx,g,y),hp,term,ans in batch:
                            arrays.append(torch.nn.functional.pad(torch.where(idx!=0,idx+offset,idx),(0,width2-idx.shape[1])))
                            tables.append(tab);offset+=len(tab)
                        result_vec=net(torch.cat(tables).to(device),torch.cat(arrays).to(device),max(v[0][2] for v in batch)).cpu()
                        if rep==0:
                            pos=0
                            for (tab,idx,g,y),hp,term,ans in batch:
                                pred=result_vec[pos:pos+len(y)];pos+=len(y);errors.append(float((pred-y).abs().max()))
                                base=iter(y.tolist());new=iter(pred.tolist())
                                a=[h if t else h-next(base) for h,t in zip(hp,term)]
                                b=[h if t else h-next(new) for h,t in zip(hp,term)]
                                live=[i for i,t in enumerate(term) if not t or hp[i]>0] or list(range(len(hp)))
                                assert max(live,key=a.__getitem__)==ans
                                order=sorted(live,key=b.__getitem__,reverse=True)
                                flip=order[0]!=ans
                                near=len(order)>1 and b[order[0]]-b[order[1]]<=1e-4
                                flips+=flip;flagged+=near;unflagged_flips+=flip and not near
                                for i in live:
                                    for k in live:
                                        if i>=k:continue
                                        comparisons+=1;directions+=(a[i]>a[k])!=(b[i]>b[k]) or (a[i]<a[k])!=(b[i]<b[k])
                    if rep:rows.append(time.perf_counter()-start)
                result[f"{device}-{width}"]=dict(repeats=rows,menus=len(data),max_abs=max(errors),selection_flips=flips,pair_order_or_tie_changes=directions,pairs=comparisons,near_top_1e4_hp=flagged,flips_outside_near_top=unflagged_flips)
    filename="batch-reverse.json" if reverse else "batch-inference.json"
    (OUT/filename).write_text(json.dumps(dict(device=torch.cuda.get_device_name(0),torch=torch.__version__,fp32=True,results=result)))
if __name__=="__main__":
    if "worker" in sys.argv:test()
    else:
        capture()
        subprocess.run([REPO.parent/"rep3e-build/venv/Scripts/python.exe",__file__,"worker"],check=True)
