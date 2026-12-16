"""Finish candidate size buckets after the first bounded pass. Read only long, non-reparse paths."""
from rp_copies5 import *
from rp_pool5 import put5
from rp_links5 import CONTROL
from pathlib import Path

MERGED=CONTROL/"merged-copies.json.gz"


def regular(path):
    return Path("\\\\?\\"+str(path))


def reopen(x):
    p=SCOPE/x[0]
    assert p.is_relative_to(SCOPE) and ".." not in p.parts
    for d in reversed(p.parents[:len(p.relative_to(SCOPE).parts)]):
        if regular(d).lstat().st_file_attributes&1024:
            raise ValueError("parent changed")
    if list(attrs(p))!=x[1:]:
        raise ValueError("file changed")
    return regular(p)


def scan_more():
    gate(300000000)
    old=read(COPIES)
    assert old["complete"]==pin(DEST/"complete.json")
    groups=defaultdict(list)
    for x,aliases in physical():
        p,v,i,n,l,b,a,t=x
        if n!=1 or l<LIMIT or not b or t>=START.timestamp() or a&0x4a00 or b%4096:
            continue
        k=kind(p)
        if k not in TYPES or "/.git/" in p or p.startswith("sts2-assets/experiment-logs/outer-replay-"):
            continue
        groups[(l,p.rsplit(".",1)[-1].lower())].append(x)
    work=[g for g in groups.values() if len(g)>1 and any(not protected(x[0],kind(x[0])) for x in g)]
    work.sort(key=lambda g:(-g[0][4]*(len(g)-1),g[0][0]))
    assert len(work)==7144 and sum(len(g)*g[0][4] for g in work)==49_459_985_897
    full=old["full"].copy()
    existing={p:k for k,paths in full.items() for p in paths}
    errors=old["errors"].copy()
    verified=0
    todo=sum(len(g) for g in work[1000:])
    spent=0
    overlap=0
    # At the 1,000th bucket the original reader had consumed 34.132 GB with
    # budget 36 GB. Recheck the entire remaining range AND all long path gaps.
    assert max(max(x[4] for x in g) for g in work)<1_800_000_000
    for j,group in enumerate(work):
        if j<1000 and not any(x[0] in errors for x in group):
            continue
        if j%100==0:
            gate(120000000)
        if j%1000==0:
            print(j,spent,verified,len(errors),now(),flush=True)
        items=defaultdict(list)
        for x in group:
            rel=x[0]
            try:
                p=reopen(x)
                if rel in existing:
                    h=existing[rel]
                    overlap+=1
                else:
                    sha=sha256()
                    length=0
                    with p.open("rb") as f:
                        while chunk:=f.read(CHUNK):
                            sha.update(chunk)
                            length+=len(chunk)
                            if length%(32*CHUNK)==0:
                                time.sleep(.04)
                    assert reopen(x)==p and length==x[4]
                    h=sha.hexdigest()
                    spent+=length
                    verified+=1
                items[h].append(x)
                errors.pop(rel,None)
            except (ValueError,OSError) as e:
                errors[rel]=str(e)
        for h,xs in items.items():
            if len(xs)<2:
                continue
            assert len(set((x[1],x[2]) for x in xs))==len(xs)
            xs.sort(key=lambda x:(not protected(x[0],kind(x[0])),x[7],x[0]))
            names=[x[0] for x in xs]
            if h in full:
                assert set(full[h])<=set(names)
            full[h]=names
    assert len({p for v in full.values() for p in v})==sum(map(len,full.values()))
    assert not set(errors).intersection(p for paths in full.values() for p in paths)
    print(len(full),len(errors),verified,spent,overlap,flush=True)
    print(put5(MERGED,dict(source=pin(COPIES),full=full,spent=spent,rehash=verified,reused=overlap,
            raw_tail=todo,errors=errors,distinct_groups=len(work),total_candidate_logical=49459985897,
            start=1000,threshold=LIMIT,at=now().isoformat())))


if __name__=="__main__":
    scan_more()
