"""Restore a sealed milestone into a fresh directory and verify its complete deployment."""
import argparse
import os
from base import *
from with_rare import contract
from runner import seal

def restore(arm,which,dest,packed=None):
    if dest.exists() and any(dest.iterdir()):raise ValueError("choose an empty recovery directory")
    dest.mkdir(exist_ok=True,parents=True)
    item=read(OUT/"archives.json")["arms"][arm][which]
    packed=packed if packed is not None else OUT/item["file"]
    if file_hash(packed)!=item["gzip"]:raise ValueError("archive hash")
    raw=gzip.decompress(packed.read_bytes())
    if hashlib.sha256(raw).hexdigest()!=item["raw"]:raise ValueError("checkpoint hash")
    cp=torch.load(io.BytesIO(raw),map_location="cpu",weights_only=False)
    expected=contract(arm) if cp["state"]["step"]>13 or "rare_roots" in cp["rep6b"] else seal(arm)
    if cp["rep6b"]!=expected:raise ValueError("implementation, curriculum or worker mismatch")
    db,h,opt,ema,sd=learner(arm,cp)
    publish(db,h,dest)
    assert file_hash(dest/"capacity.bin")==cp["state"]["weights"]
    assert len(ema)==len(list(h.net.named_parameters())) and torch.isfinite(sd).all()
    path=dest/"latest.writing";path.write_bytes(raw);os.replace(path,dest/"latest.pt")
    return dict(arm=arm,step=cp["state"]["step"],rho=h.rho,weights=cp["state"]["weights"],
                optimizer_states=len(opt.state),sha=item["raw"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("arm",choices=ARMS);p.add_argument("which");p.add_argument("out",type=Path)
    p.add_argument("--archive",type=Path,help="external sealed checkpoint with the indexed gzip hash")
    args=p.parse_args();print(json.dumps(restore(args.arm,args.which,args.out,args.archive),ensure_ascii=False))
