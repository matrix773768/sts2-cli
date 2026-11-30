"""Final same-core replay, matrix measurements and updated policy parity."""
import os
import random
import shutil
from throughput import EXE, EXP, OUT, SCRATCH, WORK, clock, model, prior
from pathlib import Path
import json
import subprocess
import sys
import torch
from verify_capacity import load_data, reference

NATIVE=EXE.with_name("rep3d.exe")


def panels():
    for label,exe in (("reference",EXE),("final",NATIVE)):
        subprocess.run([sys.executable,"-B",Path(__file__).with_name("panel_throughput.py"),label,exe],check=True)
    env=dict(os.environ,REP3D_TAIL="1")
    root=SCRATCH/"panel"
    subprocess.run([NATIVE,"verify",root,WORK],check=True,env=env)
    raw=json.loads((root/EXP.name/"native.json").read_bytes())
    prior.save(OUT/"tail.json",{mode:{key:raw[mode][key]["tail_state_entities_actions_ns_cycles"]
                 for key in ("paired_on","paired_off")} for mode in ("B2","C+2")})
    env=dict(os.environ,REP3D_GENERIC="1")
    subprocess.run([sys.executable,"-B",Path(__file__).with_name("panel_throughput.py"),"generic",NATIVE],check=True,env=env)


def matrix():
    subprocess.run([NATIVE,"kernels",EXP.parent,OUT],check=True)
    report={}
    for name,i,o in [("dense64x64",64,64),("sparse72x64",72,64),("dense96x64",96,64),("sparse152x96",152,96)]:
        report[name]={}
        for n in (1,32):
            x=torch.randn(n,i)
            if name.startswith("sparse"):x[torch.rand_like(x)>.11]=0.
            w=torch.randn(i,o)
            y=x@w
            ns=[]
            for _ in range(11):
                t=clock()
                for _ in range(64): torch.mm(x,w,out=y)
                ns.append((clock()-t)*1e9/(64*n))
            report[name][n]=ns
    prior.save(OUT/"library-kernels.json",dict(backend=torch.__config__.show(),ns_per_row=report))


def post():
    db,records=load_data()
    proof={}
    for mode in ("B2","C+2"):
        run=SCRATCH/f"live-{mode}-4-4"
        boundary=torch.load(run/"latest.pt",weights_only=False)
        assert boundary["seal"]["exe"]==prior.digest(NATIVE)
        # Compare the exact published checkpoint on both deterministic and sampled episodes.
        test_dir=SCRATCH/("restore-"+mode)
        test_dir.mkdir(exist_ok=True)
        for name in ("capacity.bin","capacity.json"):
            shutil.copyfile(run/name,test_dir/name)
        generator=random.Random();generator.setstate(boundary["rng"])
        jobs=[dict(seed=91300000,rng=91300000,sample=False),
              dict(seed=boundary["next_seed"],rng=generator.getrandbits(63),sample=True)]
        def trace():
            prior.save(test_dir/"jobs.json",jobs)
            subprocess.run([NATIVE,"collect",EXP.parent,test_dir],check=True)
            return [prior.digest(test_dir/name) for name in ("episodes.json","rollout.bin")]
        expected=trace()
        net=model(mode,db)
        net.load_state_dict(boundary["model"])
        net.export(test_dir,db)
        assert prior.digest(test_dir/"capacity.bin")==boundary["weights"]
        assert trace()==expected
        root=SCRATCH/"post"
        refs=reference(net,db,records,root/"updated")
        hidden_max=0.
        for name in ("hidden_draw","future_rng"):
            for a,b in zip(refs["contrast","visible"],refs["contrast",name]):
                torch.testing.assert_close(a,b,atol=4e-6,rtol=1e-5)
                hidden_max=max(hidden_max,(a-b).abs().max().item())
        exp=SCRATCH/"panel"
        subprocess.run([NATIVE,"post",exp,root],check=True)
        proof[mode]=json.loads((exp/EXP.name/"updated.json").read_bytes())["updated"]
        proof[mode]["restored_trace"]=expected
        proof[mode]["restored_weights"]=boundary["weights"]
        proof[mode]["hidden_information_max_abs"]=hidden_max
        assert proof[mode]["greedy_differences"]==0
    prior.save(OUT/"post.json",proof)

if __name__=="__main__":
    prior.pin(prior.cores()[0]);torch.set_num_threads(1)
    matrix()
    panels()
    subprocess.run([NATIVE,"cache-bench",SCRATCH/"panel",WORK],check=True)
    shutil.copyfile(SCRATCH/"panel/cache-bench.json",OUT/"cache-bench.json")
    post()
    from unittest.mock import patch
    import smoke
    directory=SCRATCH/"rep3c-restore-check"
    directory.mkdir(exist_ok=True)
    shutil.copyfile(WORK/"dataset.json",directory/"dataset.json")
    with patch.object(smoke,"WORK",directory):
        smoke.restore()
