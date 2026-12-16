"""Content comparison only. Never hardlink, relocate, archive or remove a file."""
from domain5 import *
from rp_water5 import *
from rp_scan5 import attrs
from collections import Counter,defaultdict
from hashlib import sha256
import gzip,stat

COPIES=CONTROL/"copies.json.gz"
CHUNK=1024*1024
CAP_READ=36_000_000_000
LIMIT=192*1024
TYPES={"model","dataset","binary","output","stream","other","intermediate"}
def protected(p,t):
    x=p.lower()
    f=x.split("/")
    # All working sources, the actual engine and active ledgers stay intact,
    # even when byte-identical material exists elsewhere.
    if len(f)<3 or t in ("git","runtime","database"):
        return True
    if f[0]=="sts2-assets":
        if f[1]!="experiment-logs":
            return True
        if f[2].startswith(("outer-replay-","baseline-audit","rep22-act2","rep23-rank")):
            return True
    elif f[0].startswith("sts2-"):
        if f[1]!="logs":
            return True
    elif not f[0].startswith(("rep","infra","core","fw")):
        return True
    if any(s in x for s in ("/.git/","/site-packages/","python","/venv/","/verification-runtime/",
                "checkpoint","/weights/","/native-q8-final/","/witness","/proof","/ledger","/confirm",
                "resume","transaction","/oracle","/truth","/recovery","/model","/rollback","/manifest","/audit/")):
        return True
    return t=="model"


def current(x):
    p=local(SCOPE/x[0])
    if list(attrs(p))!=x[1:]:
        raise ValueError("file changed")
    return p


def scan():
    gate(380000000)
    group=defaultdict(list)
    sc=read(DEST/"scope.json")
    assert sc["volume"]["fs"]=="NTFS" and not sc["volume"]["block_clone"]
    for x,aliases in physical():
        p,v,i,n,l,b,a,t=x
        if n!=1 or l<LIMIT or not b or t>=START.timestamp() or a&0x4a00 or b%4096:
            continue
        k=kind(p)
        if k not in TYPES or "/.git/" in p or p.startswith("sts2-assets/experiment-logs/outer-replay-"):
            continue
        suffix=p.rsplit(".",1)[-1].lower()
        group[(l,suffix)].append(x)
    groups=[g for g in group.values() if len(g)>1 and any(not protected(x[0],kind(x[0])) for x in g)]
    groups.sort(key=lambda g:(-g[0][4]*(len(g)-1),g[0][0]))
    print("size pairs",len(groups),sum(len(g)*g[0][4] for g in groups),flush=True)
    spent=0
    samples=completed=skipped=0
    errors={}
    full={}
    method=defaultdict(int)
    for j,g in enumerate(groups):
        if j%100==0:
            gate(170000000)
        if j%500==0:
            print(j,len(groups),spent,now(),flush=True)
        prefix=defaultdict(list)
        for x in g:
            try:
                p=current(x)
                with p.open("rb") as f:
                    a=f.read(8192)
                    f.seek(-8192,2)
                    b=f.read(8192)
                spent+=len(a)+len(b)
                samples+=1
                prefix[sha256(a+b).hexdigest()].append(x)
            except (ValueError,OSError) as e:
                errors[x[0]]=str(e)
        for xs in prefix.values():
            if len(xs)<2 or all(protected(x[0],kind(x[0])) for x in xs):
                continue
            by=defaultdict(list)
            for x in xs:
                if spent+x[4]>CAP_READ:
                    skipped+=1
                    continue
                try:
                    p=current(x)
                    digest=sha256()
                    with p.open("rb") as f:
                        length=0
                        while data:=f.read(CHUNK):
                            digest.update(data)
                            length+=len(data)
                            spent+=len(data)
                            if length%(16*CHUNK)==0:
                                time.sleep(.025)
                    assert current(x)==p and length==x[4]
                    by[digest.hexdigest()].append(x)
                    completed+=1
                except (ValueError,OSError) as e:
                    errors[x[0]]=str(e)
            for h,ys in by.items():
                if len(ys)<2:
                    continue
                assert len({(q[1],q[2]) for q in ys})==len(ys)
                ys.sort(key=lambda x:(not protected(x[0],kind(x[0])),x[7],x[0]))
                # Always retain one complete verification copy, including
                # collisions between several cold (otherwise movable) groups.
                full[h]=[x[0] for x in ys]
                method[kind(ys[0][0])]+=sum(x[5] for x in ys[1:] if not protected(x[0],kind(x[0])))
        if j%25==0:
            time.sleep(.035)
    print(len(full),len(errors),method,spent,completed,skipped,flush=True)
    print(put5(COPIES,dict(complete=pin(DEST/"complete.json"),time=now().isoformat(),full=full,
        limit=LIMIT,spent=spent,samples=samples,hashed=completed,skipped=skipped,errors=errors,types=dict(method))))


if __name__=="__main__":
    scan()
