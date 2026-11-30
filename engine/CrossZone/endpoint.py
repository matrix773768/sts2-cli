"""Load the sealed optimizer checkpoints; compare deployed heads at the final weights."""
import hashlib
import json
import shutil
import subprocess
import torch
import numpy as np
from ppo import WORK,EXP,EXE
from verify import collate,batchmode,model,record,export,save
@torch.no_grad()
def main():
    torch.set_num_threads(1)
    db=json.loads((WORK/"dataset.json").read_bytes())
    records=[record(q,np.asarray([r[1] for r in db["rows"]])) for q in db["records"]]
    stage=WORK/"final-parity";stage.mkdir(exist_ok=True)
    refs=json.loads((WORK/"reference.json").read_bytes())
    for mode in ("A","B","P2","C","P1"):
        dst=stage/mode;dst.mkdir(exist_ok=True)
        if mode in ("C","P1"):
            for f in (WORK/mode).glob("*.bin"):shutil.copyfile(f,dst/f.name)
            continue
        source=WORK/("ppo-"+mode)
        cp=torch.load(source/"latest.pt",weights_only=False,map_location="cpu")
        assert cp["seal"][0]==hashlib.sha256(EXE.read_bytes()).hexdigest()
        net=model(mode,db);net.load_state_dict(cp["model"]);net.eval()
        export(net,dst,db)
        for f in dst.glob("*.bin"):assert f.read_bytes()==(source/f.name).read_bytes()
        out=[]
        for i in range(0,len(records),16):
            rs=records[i:i+16];lo,lp,v,_=net(collate(rs,batchmode(mode)));off=0
            for j,r in enumerate(rs):
                out.append([lo[off:off+r.m].tolist(),lp[off:off+r.m].exp().tolist(),v[j].tolist()]);off+=r.m
        refs[mode]=out
    save(stage/"reference.json",refs)
    root=stage/"experiments";(root/"m1-rep-0").mkdir(parents=True,exist_ok=True);(root/"m1-rep-3b").mkdir(exist_ok=True)
    shutil.copyfile(EXP.parent/"m1-rep-0/panel.json",root/"m1-rep-0/panel.json")
    subprocess.run([EXE,"verify",root,stage],check=True)
    data=json.loads((root/"m1-rep-3b/native.json").read_bytes())
    save(EXP/"endpoint-parity.json",dict(cases=len(records),legal_rows=sum(r.m for r in records),
         max_errors={m:data[m]["parity"] for m in ("A","B","P2")}))
if __name__=="__main__":main()
