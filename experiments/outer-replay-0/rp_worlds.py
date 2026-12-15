"""Preassign whole ancestors before observing any panel result, including engine seed folding."""
from hashlib import sha256

MASK=2**64-1
P1=11400714785074694791
P2=14029467366897019727
P3=1609587929392839161
P4=9650029242287828579
P5=2870177450012600261


def rot(x,n):
    x &= MASK
    return ((x<<n)|(x>>(64-n)))&MASK


def short_hash(b):
    """XXH64, seed 0, short messages only (v0.113.0)."""
    assert len(b)<32
    h=(P5+len(b))&MASK
    while len(b)>=8:
        h^=(rot(int.from_bytes(b[:8],"little")*P2,31)*P1)&MASK
        h=(rot(h,27)*P1+P4)&MASK
        b=b[8:]
    if len(b)>=4:
        h^=(int.from_bytes(b[:4],"little")*P1)&MASK
        h=(rot(h,23)*P2+P3)&MASK
        b=b[4:]
    for v in b:
        h^=(v*P5)&MASK
        h=(rot(h,11)*P1)&MASK
    h=((h^(h>>33))*P2)&MASK
    h=((h^(h>>29))*P3)&MASK
    return h^(h>>32)


def identity(seed):
    canonical="1NFRA3A"+str(seed)
    root=short_hash(canonical.encode())
    return dict(seed=seed,canon=canonical,master=str(root),low32=root & 0xffffffff)


def partitions():
    assert short_hash(b"")==0xef46db3751d8e999
    assert short_hash(b"abc")==0x44bc2cf5ad770999
    # Four engineering ancestors incl. s01. Independent test has no inspection or labels until lock.
    panels=dict(engineering=[identity(n) for n in range(1692417281,1692417285)])
    for label,size in [("development",16),("holdout",8)]:
        panels[label]=[]
        for n in range(size):
            key=sha256(f"replay0/v1/a0ef953/{label}/{n}".encode()).digest()
            panels[label].append(identity(1725000000+int.from_bytes(key,"big")%5000000))
    all_rows=sum(panels.values(),[])
    for k in ("seed","canon","master","low32"):
        assert len({x[k] for x in all_rows})==len(all_rows)
    return panels


if __name__=="__main__":
    from rp_env import JOB,now
    from rp_run import put
    print(put(JOB/"partitions.json",dict(time=now().isoformat(),groups=partitions())))
