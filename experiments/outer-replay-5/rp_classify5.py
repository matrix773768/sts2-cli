"""Exclusive retention layers. The only writes are new review indexes in the RP5 namespace."""
from domain5 import *
from rp_copies5 import protected,current
from rp_morecopies5 import MERGED as COPIES
from rp_water5 import *
from rp_cache5 import CACHE_PROOF
from rp_tables5 import write
import subprocess
from hashlib import sha256
import gzip,datetime as dt

ROOTS=("sts2-cli","sts2-infra","sts2-infra3a","sts2-infra3b","sts2-rep","rep12h-night-work")
ARCHIVE=re.compile(r"^(?:rep(?:9|10|11|12|13|14|15|16|17|18|19|20|21|22|23)[a-z0-9.-]*|throughput-[a-z0-9.-]+|outer-(?:rl|search)-[a-z0-9.-]+)$")
COLD=re.compile(r"^(?:m1[-_]|inf[0-9]|infra|core|nosl|hot|hk|rep[0-9]|h[0-9]|pre[0-9]|test-engine|sv[0-9]|night|d[0-9]|search|dev[-_]|p[01][-_.]|sim|fast|g[0-9]|train|solver|audit|act[0-9]|experiment|rollout|pilot|run-|capacity|perf|benchmark|smoke|combat|b[0-9]|battle|policy|sample|baseline|trace|replay|teacher|dataset|debug)")
HOLD=re.compile(r"(?:/|^)(?:independent|confirm|recovery|restore|resume|rollback|restart|pending|transaction|witness|verification|oracle|truth|state-dict|validation|proof|final-proof|audit|ledger|seals?|[a-z0-9_-]*checkpoint|frozen|manifest|(?:cold-)?replay-verified|parent|locked|backup|(?:in)?complete|holdout|blind|official|native-q|windows-job|jobs)(?:[0-9./_-]|$)")
BUILD=re.compile(r"(^|/)(?:proof-)?target(?:-[a-z0-9.]+)?/(?:release|debug)/(?:deps|build|incremental)/")
WEIGHT=re.compile(r"(^|/)(?:weights?|models?|u5313|policies|actor|strategy|best[-_]?weights|saves|teacher-model)(?:[0-9./_-]|$)")
SOURCE=CONTROL/"core-links.json.gz"
def dependency():
    d=read(BOOK)
    checked=d["verified"]
    assert all(checked.values())
    counts=Counter()
    critical={}
    external=defaultdict(set)
    consumers=defaultdict(set)
    links=defaultdict(set)
    for p,v in d["assets"].items():
        g,n=buckets(p)
        counts[g]+=1
        for ref,h in v.items():
            if (ref.startswith("sts2-rep/configs/rep-battle") or ref.startswith("sts2-rep/experiments/outer-replay-") or
                ref.startswith("sts2-assets/experiment-logs/outer-replay-") or ref=="sts2-rep/experiments/outer-rl-0/backend.json"):
                critical[p]=ref
            if ref.endswith((".json",".json.gz")):
                pieces=ref.split("/")
                if pieces[1:2]==["experiments"]:
                    links[g].add(pieces[2])
                if any(t in ref.lower() for t in ("restore","lineage","checkpoint","resume","recover","transaction","parent","-model","sealed","-index")):
                    external[g].add(ref)
    for k,vs in d["consumers"].items():
        if k.startswith("logs/"):
            for root in ROOTS:
                consumers[root+"/"+k].update(vs)
        else:
            consumers["sts2-assets/"+k].update(vs)
    mandatory=list(d["manifests"])
    for p in ("experiments/m1-rep-23-rank-1/archive.json","experiments/m1-rep-20-outer-3/lineage.json",
              "experiments/throughput-8/archive.json","experiments/m1-rep-17-capacity-1e/first/packing-recovery.json",
              "experiments/m1-rep-11c/model-index.json","experiments/outer-rl-3/recovery.json",
              "experiments/outer-replay-4/results/manifest.json","configs/rep-battle-official.json"):
        assert "sts2-rep/"+p in mandatory,p
    assert all(not subprocess.check_output(["git","-C",str(SCOPE/x),"ls-files","-z","--","logs"]) for x in ROOTS)
    tolist=lambda m:{k:sorted(v) for k,v in m.items()}
    print(put5(SOURCE,dict(origin=pin(BOOK),counts=counts,paths=critical,checks=checked,
        references=tolist(links),external=tolist(external),consumers=tolist(consumers),
        linked=len(d["assets"]),metadata=len(d["manifests"]),scripts=len(d["scripts"]),read_errors=d["failed"])))
    print("consumers",len(critical),len(checked),len(external),len(consumers),flush=True)


def linked(rebuilt,hold):
    b=read(COPIES)
    def keep_required(path):
        # All duplicate names have passed identity, size and allocation checks.
        # Prefer an already protected name as the retained copy.
        if protected(path,kind(path)):
            return True
        group,depth=buckets(path)
        meta=(path,None,"1",1,4096,4096,0,0)
        grade,_=reason(meta,group,depth,kind(path),hold,set(),{path:True},set(),set(),rebuilt)
        return grade=="P"
    keep=set()
    drops={}
    for digest,paths in b["full"].items():
        paths=sorted((p for p in paths if p not in rebuilt),key=lambda p:not keep_required(p))
        if len(paths)<2:
            continue
        copy=paths[0]
        keep.add(copy)
        for p in paths[1:]:
            if not protected(p,kind(p)):
                drops[p]=(digest,copy)
            else:
                keep.add(p)
    assert not keep.intersection(drops)
    return keep,drops


def reason(x,group,n,typ,hold,backup,copies,problem,pinned,rebuilt):
    rel,v,uid,links,l,b,attr,when=x
    q=rel.lower()
    if links!=1:
        return "P","links"
    if attr&0x4a00 or b%4096 or b<0 or not uid.strip("0"):
        return "P","uncertain"
    if when>=int(START.timestamp()) or group in problem:
        return "P","recent"
    if rel in hold or rel in backup or rel in pinned:
        return "P","direct" if rel not in backup else "retained"
    if rel in rebuilt:
        assert rebuilt[rel]["bytes"]==l and rebuilt[rel]["allocated"]==b
        return "A","rebuilt"
    if typ=="git" or "/.git/" in q:
        return "P","git"
    f=rel.split("/")
    area=f[0]
    if area=="sts2-assets":
        if f[1]!="experiment-logs":
            return "P","foundation"
        exp=f[2].lower()
        if exp.startswith("outer-replay-"):
            return "P","replay"
        if not ARCHIVE.fullmatch(exp) or exp.startswith(("baseline-audit","rep9b1","rep9b-v1","rep9a","rep7")):
            return "P","active_bank"
    elif area in ROOTS:
        if f[1:2]!=["logs"] or len(f)<4:
            return "P","workspace"
        exp=f[2].lower()
    else:
        if rel in copies:
            return "B","duplicate"
        return "P","tools"
    if typ in ("database","model","runtime") or WEIGHT.search(q):
        return "P","transaction"
    if HOLD.search(q) or any(term in q for term in ("-proof","/proofs/","-confirm","-ledger","-recovery",
            "witness","_confirm","official-","-independent","/independent","/resume-","/reproduc","-rollback","-transaction")):
        return "P","evidence"
    if area=="sts2-assets" and exp.startswith("rep23-rank-1") and ("round3" in q or "packed" in q):
        return "P","transaction"
    if rel in copies:
        return "B","duplicate"
    if not b:
        return "P","empty"
    if typ=="intermediate" and area=="sts2-assets" and BUILD.search(q) and q.endswith((".rmeta",".rlib",".d")):
        # A requires a matching source/lock pair AND absence from live/archived pins.
        return "P","compiler_pending"
    if area=="sts2-assets":
        if typ=="dataset":
            return "C","features"
        if typ=="stream" and q.endswith((".gz",".jsonl",".zst")):
            return "C","research"
        if typ=="output":
            return "C","stdout"
        if typ=="source-index" and q.endswith(".json") and "/panels/" in q and l>8192:
            return "C","research"
    elif COLD.match(exp):
        if typ=="output":
            return "C","stdout"
        if typ=="dataset":
            return "C","features"
        if typ=="stream" or (q.endswith(".json") and l>=65536 and not any(
                y in q for y in ("index","contract","status","receipt","runmeta","config","meta.","plan."))):
            return "C","research"
    return "P","unresolved"


def summary(mark,preview=False):
    gate(500000000)
    control=read(SOURCE)
    from rp_sparse5 import TREE_TALLY as TREE_EVIDENCE
    hold=set(control["paths"])|set(control["checks"])|set(read(TREE_EVIDENCE)["paths"])
    copies_meta=None if preview else read(COPIES)
    rebuilt=read(CACHE_PROOF)["files"]
    backup,copies=(set(),{}) if preview else linked(rebuilt,hold)
    uncertain=set() if preview else set(copies_meta["errors"])
    gap_groups=set()
    from rp_gaps5 import RECEIPT
    fix=read(RECEIPT)
    recovered={pair[0] for pair in fix["fixed"]}
    gaps=fix["skipped"]
    for f in sorted(DEST.glob("*.done.json")):
        for name,fault in read(f)["gaps"]:
            try:
                rel=Path(name).relative_to(SCOPE).as_posix() if Path(name).is_absolute() else name
                g,n=buckets(rel)
                assert not rel.startswith("..")
            except (ValueError,AssertionError):
                rel=f.name
                g=rel
            if fault!="reparse" and rel not in recovered:
                gap_groups.add(g)
    counts=Counter()
    categories=defaultdict(Counter)
    index={}
    codes=Counter()
    listing=CONTROL/(mark+".jsonl.gz")
    assert not listing.exists()
    temp=listing.with_suffix(f".{time.time_ns()}.part")
    mapping={}
    plan=read(DEST/"scope.json")
    assert plan["volume"]["fs"]=="NTFS" and not plan["volume"]["block_clone"]
    with temp.open("xb") as out,gzip.GzipFile(filename="",fileobj=out,mode="wb",compresslevel=1,mtime=0) as f:
        for j,(x,aliases) in enumerate(physical()):
            if j%100000==0:
                gate(390000000)
                if j%500000==0:
                    print(j,now(),flush=True)
            loc,v,uid,n,l,b,attr,t=x
            group,depth=buckets(loc)
            typ=kind(loc)
            grade,why=reason(x,group,depth,typ,hold,backup,copies,gap_groups,uncertain,rebuilt)
            if grade!="P":
                assert not aliases and n==1 and v==plan["volume"]["serial"]
                assert loc not in hold and loc not in backup
            if grade=="B":
                assert loc in copies and copies[loc][1] in backup
            groupid=(v,group,why,grade)
            if groupid not in mapping:
                code=grade+"-"+sha256("|".join(groupid).encode()).hexdigest()[:12]
                mapping[groupid]=code
                assert code not in index
                index[code]=dict(id=code,group=group,volume=v,category=why,grade=grade,files=0,names=0,
                           logical=0,physical=0,first=t,last=t,types=Counter(),example=loc,largest=0)
            code=mapping[groupid]
            entry=index[code]
            entry["files"]+=1
            entry["names"]+=len(aliases)+1
            entry["logical"]+=l
            entry["physical"]+=b
            entry["first"]=min(entry["first"],t)
            entry["last"]=max(entry["last"],t)
            entry["types"][typ]+=b
            if b>entry["largest"]:
                entry.update(example=loc,largest=b)
            codes[grade]+=b
            categories[grade][why]+=b
            counts["physical"]+=b
            counts["logical"]+=l
            counts["files"]+=1
            if not preview:
                copy=(rebuilt[loc]["sha256"],rebuilt[loc]["copy"]) if grade=="A" else copies[loc] if grade=="B" else None
                f.write(orjson.dumps([code,loc,v,uid,n,l,b,attr,t,aliases,copy])+b"\n")
    previous=read(PROJ)
    assert all(counts[k]==previous["measured"][k] for k in counts)
    temp.rename(listing)
    print(codes,categories["C"],categories["P"],flush=True)
    print(put5(CONTROL/(mark+".json.gz"),dict(files=pin(listing),rules=sha(HERE/"rp_classify5.py"),index=index,
          codes=codes,category=categories,totals=counts,breakdown=pin(PROJ),gaps=gaps,dependencies=pin(SOURCE),
          duplicates=pin(COPIES) if not preview else None,regenerated=pin(CACHE_PROOF),other_trees=pin(TREE_EVIDENCE),
          extended=pin(RECEIPT),preview=preview)),flush=True)


if __name__=="__main__":
    if sys.argv[1]=="dependencies":
        dependency()
    else:
        summary(sys.argv[1],"preview" in sys.argv)
