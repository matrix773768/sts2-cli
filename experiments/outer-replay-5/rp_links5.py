"""Project-only dependency evidence, without executing historical code or loading any pickle."""
from domain5 import *
from rp_pool5 import put5
from rp_scan5 import SCOPE,DEST,attrs
from collections import Counter,defaultdict
import re,subprocess,gzip,stat

CONTROL=JOB/"storage"
BOOK=CONTROL/"dependencies.json.gz"
PATTERN=re.compile(r"manifest|ledger|archive|transaction|recovery|parent|lineage|polic[yie]|checkpoint|backend|restore|resume|(^|[-_.])(model|data|external)-index|frozen|sealed|identity|verify|closed|handoff",re.I)
SOURCE=re.compile(r"(?:^|/)(?:engine/|configs/)|restore|resume|recover|train|manifest|archive|lineage|checkpoint|transaction|parent",re.I)
ASSETS=("engine-builds/","checkpoints/","experiment-logs/","tactical-labels/","trajectories/","manifests/")
SCHEME=re.compile(r"(?:^|/)(engine-builds|checkpoints|experiment-logs|tactical-labels|trajectories|manifests)/(.*)")
EXTERNAL=re.compile(r"(?:^|/)(sts2-cli|sts2-infra|sts2-infra3[ab]|rep[0-9a-z]+-(?:work|build|night))/(.*)")
HEX=re.compile("[a-f0-9]{64}")
WORDS=re.compile(rb"(?:experiment-logs|engine-builds|checkpoints|tactical-labels|trajectories|logs)[/\\][a-zA-Z0-9._-]+")
USE=re.compile(rb"recovery|resume|transaction|checkpoint|rollback|parent|backup|restore|immutable|read.only|external.index|ancestor|manifest|lineage|sealed",re.I)

def local(p):
    # All source paths are either tracked or selected from an explicit physical root.
    for q in [p,*p.parents]:
        if q==SCOPE:
            return p
        if q.lstat().st_file_attributes&1024:
            raise ValueError("reparse")
    raise ValueError("outside")


def key(raw):
    if not isinstance(raw,str) or len(raw)>900:
        return
    line=raw.replace("\\","/").strip()
    m=SCHEME.search(line)
    n=EXTERNAL.search(line)
    if n:
        return n[1]+"/"+n[2]
    if m:
        return "sts2-assets/"+m[1]+"/"+m[2]


def walk(x):
    if isinstance(x,dict):
        h=x.get("sha256") or x.get("sha")
        y=key(x.get("path"))
        if y:
            yield y,h if isinstance(h,str) and HEX.fullmatch(h) else None
        for k,v in x.items():
            if k=="path":
                continue
            if isinstance(v,str):
                if HEX.fullmatch(v) and (u:=key(k)):
                    yield u,v
                elif (u:=key(v)):
                    yield u,None
            elif isinstance(v,(list,dict)):
                yield from walk(v)
    elif isinstance(x,list):
        for v in x:
            yield from walk(v)


def deps():
    gate(600000000)
    plan=read(DEST/"scope.json")
    assert plan["root"]==str(SCOPE)
    origins={}
    scripts={}
    failures={}
    refs=defaultdict(dict)
    roots=defaultdict(set)
    checked={}
    files=subprocess.check_output(["git","ls-files","-z","--","configs","experiments","engine","docs/CODEX_HANDOFF.md",
              "docs/local-storage-audit.md","docs/outer-replay-design-notes.md"],cwd=REPO).decode().split("\0")
    core=["configs/rep-battle-official.json","experiments/outer-rl-0/backend.json"]
    extra=[ASSET/"manifests/rep7a-certified-v2.json",SECOND/"stage2/backend.json",
           *[f/"closed.json" for f in (SECOND,THIRD,FOURTH)],SCOPE/"storage-emergency-0/focused-plan-protected.json"]
    only=[REPO/f for f in files if f and not f.startswith("experiments/outer-replay-5/")]
    for j,p in enumerate(only+extra):
        k=p.relative_to(SCOPE).as_posix()
        source=p.suffix.lower() in (".py",".ps1",".rs") and SOURCE.search(k)
        doc=p.suffix==".md" and p.parent==REPO/"docs"
        if not source and not doc and not ((p.name.endswith((".json",".json.gz")) and
                (PATTERN.search(p.name) or k.startswith("sts2-rep/configs/"))) or p in extra):
            continue
        if j%100==0:
            gate(350000000)
        try:
            f=local(p)
            fp=sha(f)
            if f.stat().st_size>45_000_000:
                failures[k]="index>45MB, signature only"
                origins[k]=dict(sha256=fp,n=0)
                continue
            if source or doc:
                b=f.read_bytes()
                links=sorted(set(x.decode().replace("\\","/") for x in WORDS.findall(b)))
                actions=Counter(x.decode("ascii").lower() for x in USE.findall(b))
                for group in links:
                    roots[group].add(k)
                scripts[k]=dict(sha256=fp,scopes=links,methods=actions)
                continue
            x=read(f)
            count=0
            for path,h in walk(x):
                if "/../" in path or len(path)>470:
                    continue
                refs[path][k]=h or refs[path].get(k)
                count+=1
            meta=dict(sha256=fp,n=count)
            if isinstance(x,dict):
                meta["keys"]=list(x)[:10]
                for name in ("active_after","state","sealed","complete","status","base","freeze"):
                    if isinstance(x.get(name),(int,bool,str)) and len(str(x[name]))<200:
                        meta[name]=x[name]
            origins[k]=meta
        except (OSError,ValueError,TypeError) as e:
            failures[k]=str(e)[:200]
    for name in core:
        k="sts2-rep/"+name
        assert k in origins
        for path,r in refs.items():
            if r.get(k) and "sts2-assets/" in path[:14]:
                p=SCOPE/path
                if p.is_file():
                    checked[path]=sha(local(p))==r[k]
                else:
                    checked[path]=None
    for name in ("proof3","collector"):
        p=sealed()[name]
        checked["sts2-assets/"+p["path"]]=sha(open_pin(p))==p["sha256"]
    assert all(v is not False for v in checked.values())
    print(len(origins),len(scripts),len(refs),len(roots),len(checked),len(failures),list(failures.items())[:2],flush=True)
    print(put5(BOOK,dict(scanned=now().isoformat(),tracked=HEAD,manifests=origins,scripts=scripts,
        assets=dict(refs),consumers={g:sorted(v) for g,v in roots.items()},failed=failures,verified=checked)))


if __name__=="__main__":
    deps()
