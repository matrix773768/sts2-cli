"""Read already-local Git blobs only for explicit skip-worktree source paths."""
from rp_tree5 import *
import os,hashlib

TREE_TALLY=CONTROL/"all-trees.json.gz"


def fill():
    gate(210000000)
    data=read(TREE_EVIDENCE)
    tree="sts2-infra3b"
    assert query(tree,"rev-parse","HEAD").strip()==data["summary"][tree]["head"]
    index=query(tree,"ls-files","-t","-s","-z")
    blob={}
    for line in index.split("\0"):
        if not line.startswith("S "):
            continue
        a,name=line.split("\t",1)
        mark,mode,h,pos=a.split()
        if mode in ("100644","100755") and pos=="0":
            blob[tree+"/"+name]=h
    data["from_index"]={}
    assert all(k in blob and why=="FileNotFoundError" for k,why in data["failures"].items())
    env=dict(os.environ,GIT_NO_LAZY_FETCH="1",GIT_TERMINAL_PROMPT="0")
    with subprocess.Popen(["git","-C",str(SCOPE/tree),"cat-file","--batch"],env=env,stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as cli:
        for key in list(data["failures"]):
            h=blob[key]
            cli.stdin.write(h.encode()+b"\n")
            cli.stdin.flush()
            header=cli.stdout.readline().decode().strip().split()
            if header[-1]=="missing":
                continue
            assert header[:2]==[h,"blob"] and int(header[2])<=8_000_000
            b=cli.stdout.read(int(header[2]))
            assert cli.stdout.read(1)==b"\n"
            assert h==hashlib.sha1(b"blob "+header[2].encode()+b"\0"+b).hexdigest()
            data["from_index"][key]=h
            data["files"][key]=sha256_fn(b)
            del data["failures"][key]
            b=b.replace(b"\\\\",b"/").replace(b"\\",b"/")
            for m in LOG_PATH.finditer(b):
                root=tree+"/logs/"+m[1].decode("ascii")
                refs=data["consumers"].setdefault(root,[])
                if key not in refs:
                    refs.append(key)
                if ACTIONS.search(key):
                    paths=data["sensitive"].setdefault(root,[])
                    if key not in paths:
                        paths.append(key)
                    if m[2] and not b".." in m[2]:
                        data["paths"][root+m[2].decode("ascii")]=key
        cli.stdin.close()
        assert cli.wait()==0
    data.update(distinct=len(set(data["files"].values())),parent=pin(TREE_EVIDENCE))
    print(len(data["files"]),data["distinct"],len(data["from_index"]),len(data["failures"]),flush=True)
    print(put5(TREE_TALLY,data))


if __name__=="__main__":
    fill()
