from collections import defaultdict
import json
import pickle
import subprocess
import sys

import torch
from paths import EXP, NATIVE, OUT, ROOT, SCRATCH, WORK, prior, model, FORMS, batch
from verify_capacity import load_data
from learner import update as reference_update
from learner_gpu import network, update
from rollout import transfer


def configure():
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False


def environment():
    assert torch.cuda.is_available()
    props=torch.cuda.get_device_properties(0)
    x=torch.randn(64,64,device="cuda",requires_grad=True)
    before=x.detach().clone()
    opt=torch.optim.Adam([x],lr=.002)
    a,b=torch.cuda.Event(enable_timing=True),torch.cuda.Event(enable_timing=True)
    a.record()
    (x@x.T).square().mean().backward()
    opt.step()
    b.record()
    torch.cuda.synchronize()
    assert torch.isfinite(x).all() and not torch.equal(x,before)
    from importlib.metadata import version
    from pathlib import Path
    from ctypes import Structure, c_uint32, c_uint64, byref, windll, sizeof
    class Memory(Structure):
        _fields_=[("length",c_uint32),("load",c_uint32)]+[(k,c_uint64) for k in
                  ("physical","available","page","free_page","virtual","free_virtual","extended")]
    mem=Memory()
    mem.length=sizeof(mem)
    assert windll.kernel32.GlobalMemoryStatusEx(byref(mem))
    base=subprocess.check_output([sys._base_executable,"-c","import torch;print(torch.__version__)"],text=True).strip()
    prior.save(OUT/"environment.json",dict(host_memory=mem.physical,base_torch=base,
        venv_config=(Path(sys.prefix)/"pyvenv.cfg").read_text(),dependencies={p:version(p) for p in
        ("numpy","filelock","fsspec","jinja2","MarkupSafe","mpmath","networkx","sympy","typing-extensions","setuptools")},python=sys.version,executable=sys.executable,base=sys._base_executable,
        torch=torch.__version__,cuda=torch.version.cuda,name=props.name,total_memory=props.total_memory,
        capability=[props.major,props.minor],bf16=torch.cuda.is_bf16_supported(),fp32_test_ms=a.elapsed_time(b),
        driver=subprocess.check_output(["nvidia-smi","--query-gpu=driver_version","--format=csv,noheader"],text=True).strip()))


@torch.no_grad()
def panel(net,records,device):
    net.eval()
    rows=[]
    for i in range(0,len(records),24):
        r=records[i:i+24]
        d=batch(r,net.mode,FORMS)
        if device=="cuda":d=transfer(d,device)
        logits,lp,v,h=net(d,direct_actor=device=="cuda")
        for li,pr,va,hi in zip(logits.cpu().split([x.m for x in r]),lp.exp().cpu().split([x.m for x in r]),
                              v.cpu(),h.cpu().split([x.n for x in r])):
            rows.append((hi,li,pr,va))
    return rows


def compare_panel(a,b):
    errors=[max(((x[i]-y[i]).abs().max().item() for x,y in zip(a,b) if x[i].numel()),default=0.) for i in range(4)]
    return dict(errors=errors,greedy=sum(x[1].numel()>0 and int(x[1].argmax())!=int(y[1].argmax()) for x,y in zip(a,b)))


def verify(mode,gpu_micro=None):
    db,records=load_data()
    cpu=model(mode,db)
    gpu=network(mode,db,"cuda")
    first=compare_panel(panel(cpu,records,"cpu"),panel(gpu,records,"cuda"))
    assert max(first["errors"])<4e-5 and first["greedy"]==0,first
    if mode=="A2":
        prior.save(OUT/"A2-parity.json",first)
        return
    with (SCRATCH/("fixture-"+mode)/"fixed.pkl").open("rb") as f:data,state=pickle.load(f)
    micro=384 if mode=="B2" else 192
    cpu_a=defaultdict(list);gpu_a=defaultdict(list)
    torch.set_rng_state(state)
    c=reference_update(cpu,torch.optim.Adam(cpu.parameters(),lr=.002),data,micro,cpu_a)
    torch.set_rng_state(state)
    g=update(gpu,torch.optim.Adam(gpu.parameters(),lr=.002),data,gpu_micro or micro,384,audit=gpu_a)
    diffs={k:float((torch.cat(cpu_a[k]).exp() - torch.cat(gpu_a[k])).abs().max()) if k=="policy"
           else float((torch.cat(cpu_a[k])-torch.cat(gpu_a[k])).abs().max()) for k in ("policy","values","grad")}
    param=max((a-b.cpu()).abs().max().item() for a,b in zip(cpu.parameters(),gpu.parameters()))
    rows=panel(gpu,records,"cuda")
    cpu_rows=panel(cpu,records,"cpu")
    after=compare_panel(cpu_rows,rows)
    bias_delta=(gpu.logit.bias.cpu()-cpu.logit.bias).item()
    after["logit_bias_delta"]=bias_delta
    after["logits_after_subtracting_bias_delta"]=max(
        (y[1]-x[1]-bias_delta).abs().max().item() for x,y in zip(cpu_rows,rows) if x[1].numel())
    vis={r.name:i for i,r in enumerate(records) if r.group=="contrast"}
    hidden=max(max(compare_panel([rows[vis["visible"]]],[rows[vis[k]]])["errors"]) for k in ("hidden_draw","future_rng"))
    root=ROOT/("verify-"+mode)
    dest=root/"updated"
    gpu.export(dest,db)
    with (dest/"reference.f32").open("wb") as f:
        for row in rows:
            for v in row:v.numpy().astype("<f4",copy=False).tofile(f)
    exp=ROOT/"verification"
    import shutil
    (exp/"m1-rep-0").mkdir(parents=True,exist_ok=True)
    (exp/EXP.name).mkdir(exist_ok=True)
    shutil.copyfile(EXP.parent/"m1-rep-0/panel.json",exp/"m1-rep-0/panel.json")
    subprocess.run([NATIVE,"post",exp,root],check=True)
    native=json.loads((exp/EXP.name/"updated.json").read_bytes())["updated"]
    result=dict(cpu_micro=micro,gpu_micro=gpu_micro or micro,before=first,after=after,gradient_and_behavior=diffs,max_parameter_change_difference=param,
                metrics_cpu=c,metrics_gpu=g,hidden=hidden,native=native,cases=len(records))
    suffix="" if gpu_micro is None else f"-m{gpu_micro}"
    prior.save(OUT/(mode+suffix+"-parity.json"),result)
    assert max(after["errors"][0],*after["errors"][2:],after["logits_after_subtracting_bias_delta"])<4e-5 and not after["greedy"] and hidden<4e-5,result
    assert max(diffs.values())<4e-5 and native["greedy_differences"]==0
    assert max(abs(c[k]-g[k]) for k in ("policy","value_mse","entropy","kl"))<4e-5


def sweep(mode, label="fixed"):
    db,_=load_data()
    with (SCRATCH/("fixture-"+mode)/"fixed.pkl").open("rb") as f:data,state=pickle.load(f)
    results=[]
    for micro,resident,pinned,precision in [(x,True,False,"fp32") for x in (32,96,192,384)]+[
            (384,False,False,"fp32"),(384,True,True,"fp32"),(384,True,False,"bf16")]:
        for rep in range(2):
            net=network(mode,db,"cuda")
            opt=torch.optim.Adam(net.parameters(),lr=.002)
            torch.set_rng_state(state)
            metrics=update(net,opt,data,micro,384,precision,resident,pinned)
            results.append(dict(micro=micro,resident=resident,pinned=pinned,precision=precision,rep=rep,**metrics))
            prior.save(OUT/(mode+"-"+label+".json"),results)


if __name__=="__main__":
    configure()
    action=sys.argv[1]
    if action=="provenance":
        import hashlib
        from paths import NATIVE
        evidence=dict(native=prior.digest(NATIVE),dataset=prior.digest(WORK/"dataset.json"),fixtures={})
        for mode in ("B2","C+2"):
            path=SCRATCH/("fixture-"+mode)/"fixed.pkl"
            with path.open("rb") as f:data,state=pickle.load(f)
            torch.set_rng_state(state)
            permutations=[torch.randperm(len(data)).numpy().astype("<i8").tobytes() for _ in range(2)]
            evidence["fixtures"][mode]=dict(rows=len(data),file_sha256=prior.digest(path),
                permutation_sha256=hashlib.sha256(b"".join(permutations)).hexdigest())
        from rollout import Rollout
        _,records=load_data()
        selection=torch.randperm(len(records),generator=torch.Generator().manual_seed(3137))
        evidence["resident_columns"]={}
        for mode in ("A2","B2","C+2"):
            corpus=Rollout(records,mode,torch.device("cuda"),True,False)
            for ids in selection.split(37):
                actual=corpus.select(ids)
                expected=corpus.cpu.select(ids)
                assert actual.keys()==expected.keys()
                for key,value in expected.items():
                    if torch.is_tensor(value):
                        assert torch.equal(actual[key].cpu(),value),(mode,key)
                    else:
                        assert actual[key]==value
            evidence["resident_columns"][mode]=len(records)
        prior.save(OUT/"provenance.json",evidence)
    elif action=="environment":environment()
    elif action=="verify":
        for mode in ("A2","B2","C+2"):verify(mode)
        verify("C+2",384)
    elif action in ("sweep","transfer"):
        for mode in ("B2","C+2"):sweep(mode,"transfer" if action=="transfer" else "fixed")
