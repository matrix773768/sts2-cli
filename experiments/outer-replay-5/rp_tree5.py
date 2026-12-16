"""Project-owned checkout references. Treat dynamic paths as unresolved, not as evidence of absence."""
from domain5 import *
from rp_links5 import local,SCOPE,CONTROL,PATTERN
from rp_scan5 import WORKTREES
from rp_pool5 import put5
from collections import defaultdict,Counter
import subprocess,re

TREE_EVIDENCE=CONTROL/"trees.json.gz"
LOG_PATH=re.compile(rb'(?i)(?:^|[/"\x27\s=])logs/([a-z0-9][\w.-]{0,128})(/[\w./-]{1,450})?')
ACTIONS=re.compile(r'(?i)recover|resum|rollback|transaction|restor|parent|certif|checkpoint|formal|official')
SCRIPTS={".py",".ps1",".rs",".toml",".cs",".sh",".yaml",".yml",".cpp",".bat"}


def query(tree,*what):
    return subprocess.check_output(["git","-C",str(SCOPE/tree),*what]).decode("utf-8")


def scan():
    gate(170000000)
    summary={}
    seen=Counter()
    failures={}
    reads={}
    refs=defaultdict(set)
    writers=defaultdict(set)
    exact={}
    protected=read(local(SCOPE/"storage-emergency-0/focused-plan-protected.json"))
    for item in protected:
        exact[item[0]]="storage-emergency-0/focused-plan-protected.json"
    for tree in WORKTREES:
        files=query(tree,"ls-files","-z").split("\0")
        assert not any(p.startswith("logs/") for p in files)
        selected=[]
        for p in files:
            if not p:
                continue
            sub=Path(p)
            if sub.parts[:2]==("experiments","outer-replay-5"):
                continue
            if (sub.suffix.lower() in SCRIPTS or
                    (sub.suffix.lower()==".json" and (sub.parts[0]=="configs" or PATTERN.search(sub.name))) or
                    (sub.parent.as_posix()=="docs" and sub.name in ("CODEX_HANDOFF.md","local-storage-audit.md"))):
                selected.append(p)
        print(tree,len(selected),flush=True)
        for i,rel in enumerate(selected):
            if i%200==0:
                gate(140000000)
            key=tree+"/"+rel
            try:
                p=local(SCOPE/key)
                if p.stat().st_size>8000000:
                    failures[key]="oversize"
                    continue
                data=p.read_bytes()
                h=sha256_fn(data)
                seen[h]+=1
                reads[key]=h
                data=data.replace(b"\\\\",b"/").replace(b"\\",b"/")
                for m in LOG_PATH.finditer(data):
                    first=m[1].decode("ascii")
                    path=tree+"/logs/"+first
                    refs[path].add(key)
                    if ACTIONS.search(rel):
                        writers[path].add(key)
                        if m[2] and not b".." in m[2]:
                            exact[path+m[2].decode("ascii")]=key
            except (OSError,ValueError) as e:
                failures[key]=type(e).__name__
        summary[tree]=dict(tracked=len(files)-1,inspected=len(selected),head=query(tree,"rev-parse","HEAD").strip())
    print(len(seen),len(failures),len(exact),len(refs),flush=True)
    print(put5(TREE_EVIDENCE,dict(at=now().isoformat(),summary=summary,failures=failures,files=reads,distinct=len(seen),
             paths=exact,consumers={k:sorted(v) for k,v in refs.items()},sensitive={k:sorted(v) for k,v in writers.items()})))


def sha256_fn(data):
    from hashlib import sha256
    return sha256(data).hexdigest()


if __name__=="__main__":
    scan()
