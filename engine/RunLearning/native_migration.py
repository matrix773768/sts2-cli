"""Compare complete native menus against the original worker and FP32 probe on the same physical trajectories."""
import gzip
import json
import shutil
import struct
import subprocess
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
root=here.parents[2]
def frames(data):
    offset=0
    columns=(("ids","<u2",1),("weights","<f4",1),("ends","<u4",1),("groups","u1",1),
             ("static_rows","<u2",1),("links","<u4",2),("focus","<u4",1),("actions","<i4",3),
             ("kinds","<u2",1),("send","<u4",3),("recv","<u4",2))
    while offset<len(data):
        selected,lp,v,r,combat=struct.unpack_from("<IfffB",data,offset)
        offset+=17
        row={}
        for key,dt,width in columns:
            n=struct.unpack_from("<I",data,offset)[0]
            offset+=4
            a=np.frombuffer(data,dt,n*width,offset)
            offset+=a.nbytes
            row[key]=(a.reshape(n,width) if width!=1 else a).tolist()
        yield row

def check(out):
    out.mkdir(exist_ok=True,parents=True)
    seed=85107001
    jobs=[dict(task="A",seed=s,rng=3*s,sample=True,prune=False,temperature=1.,audit_menu=True) for s in range(seed,seed+8)]
    reports=[]
    for name,weights,exe in (("old",root/"rep4b1-work/ready-best",root/"rep0-probe-build/target/release/rep4a1.exe"),
                             ("new",root/"rep5-work/final-migration",root/"rep5-work/target/release/rep4a1.exe")):
        dest=out/name
        dest.mkdir(exist_ok=True)
        for file in ("capacity.bin","capacity.json"):shutil.copyfile(weights/file,dest/file)
        (dest/"jobs.json").write_text(json.dumps(jobs))
        subprocess.run([exe,"collect",here.parents[1]/"experiments",dest],check=True)
        reports.append(json.loads((dest/"episodes.json").read_bytes()))
    menus=[]
    for old,new in zip(*reports):
        for k in ("seed","rng","status","steps","actions_hash","boss","pass","valid"):
            assert old[k]==new[k]
        if new["valid"]:menus.extend(new["menus"])
    batch=out/"frames.jsonl"
    with batch.open("w") as f:
        for row in frames((out/"old/rollout.bin").read_bytes()):f.write(json.dumps(row,separators=(",",":"))+"\n")
    pred=out/"original.jsonl"
    subprocess.run([root/"rep4b1-work/target/release/probe4b1.exe",root/"rep4b1-work/ready-best",batch,pred,"-1",out/"unused"],check=True)
    error={k:0. for k in ("logits","prob","values")}
    with pred.open() as f:
        for line,menu in zip(f,menus,strict=True):
            ref=json.loads(line)
            for key,arr in zip(error,menu):
                error[key]=max(error[key],float(np.max(abs(np.asarray(ref[key],np.float32)-np.asarray(arr,np.float32)))))
    assert max(error.values())==0,error
    (out/"acceptance.json").write_text(json.dumps(dict(worlds=len(jobs),menus=len(menus),
        candidates=sum(len(m[0]) for m in menus),max_error=error,actions_match=True)))
if __name__=="__main__":
    check(root/"rep5-work/native-migration")
