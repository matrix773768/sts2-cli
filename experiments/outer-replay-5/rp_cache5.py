"""Read-only recognition of a *regenerated* subset of a retired Cargo tree."""
from domain5 import *
from rp_scan5 import SCOPE,attrs
from rp_links5 import local,BOOK,CONTROL
from rp_pool5 import put5
CACHE_PROOF=CONTROL/"regenerated.json.gz"


def main():
    gate(430000000)
    sealed()
    exp=ASSET/"experiment-logs/outer-search-0/study01"
    new=JOB/"stage5a/source"
    old=exp/"cargo-target"
    checklist=REPO/"experiments/outer-search-0/external-index.json.gz"
    files=read(local(checklist))
    assert files and all("/cargo-target/" not in f["path"] for f in files)
    closed=read(local(exp/"closed.json"))
    assert closed["active"]==0 and closed["full"]>0
    inputs=[exp/t/"source" for t in ("native1q","native1s")]
    match={}
    binaries={}
    for tree in inputs:
        artifact=read(local(tree.parent/"artifact.json"))
        binary=artifact["binary"]
        f=local(ASSET/binary["path"])
        assert f.parent==tree.parent and sha(f)==binary["sha256"]
        binaries[tree.parent.name]=binary
    for tree in [*inputs,new]:
        assert local(tree/"Cargo.toml").exists()
        match[tree.parent.name]=sha(local(tree/"Cargo.lock"))
    assert len(set(match.values()))==1
    shots=[JOB/"target-live",JOB/"target-proof"]
    comp=read(local(old/".rustc_info.json"))["rustc_fingerprint"]
    assert all(read(local(r/".rustc_info.json"))["rustc_fingerprint"]==comp for r in shots)
    found={}
    n=0
    for path in sorted(old.glob("release/build/*/*/out/*")):
        if path.suffix not in (".rmeta",".rlib") or not path.name.startswith("lib"):
            continue
        key=path.relative_to(SCOPE).as_posix()
        v,i,count,size,alloc,attr,t=attrs(local(path))
        if count!=1 or attr&0x4a00 or not alloc or alloc%4096 or t>=START.timestamp():
            continue
        n+=1
        h=sha(path)
        for root in shots:
            generated=root/path.relative_to(old)
            if not generated.exists():
                continue
            gv,gi,gcount,gs,ga,at,mt=attrs(local(generated))
            if size==gs and gv==v and i!=gi and gcount==1 and mt>=START.timestamp() and h==sha(generated):
                found[key]=dict(sha256=h,bytes=size,allocated=alloc,copy=generated.relative_to(SCOPE).as_posix())
                break
    # A name pinned in any project index is ineligible even for a perfect rebuild.
    d=read(BOOK)
    kept={k:q for k,q in found.items() if k not in d["assets"]}
    print(n,len(found),len(kept),sum(t["allocated"] for t in kept.values()),flush=True)
    print(put5(CACHE_PROOF,dict(index=sha(checklist),closed=closed,manifests=pin(BOOK),locks=match,binaries=binaries,
            tried=n,compiler=comp,identical=len(found),files=kept)))


if __name__=="__main__":
    main()
