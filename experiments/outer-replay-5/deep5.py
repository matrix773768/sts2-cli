"""Optional SHA-256 walk from the published receipt indexes down to the physical trace bytes."""
from pathlib import Path
from collections import Counter
import json,hashlib,gzip


def verify_assets(root,index,rows):
    # All routes below are within this newly created evidence tree.
    prefix="experiment-logs/outer-replay-5/night/"
    sizes=Counter()
    touched=set()
    accounted=Counter()
    def checked(ref,decode=True):
        k=ref["path"].replace("\\","/")
        assert k.startswith(prefix) and ":" not in k and ".." not in Path(k).parts,k
        p=root/k
        b=p.read_bytes()
        assert len(b)==ref["bytes"] and hashlib.sha256(b).hexdigest()==ref["sha256"],k
        if k not in touched:
            sizes["physical_bytes"]+=len(b)
            touched.add(k)
        if decode:
            return json.loads(gzip.decompress(b) if k.endswith(".gz") else b)

    def chain(label,ref):
        info=checked(ref)
        assert info["who"]=="O96-SF8" and info["diagnostic"]
        assert len(info["bouts"])==1+int(info["bouts"][0]["mark"]["won"])
        assert info["win"]==(len(info["bouts"])==2 and info["bouts"][1]["mark"]["won"])
        checked(info["ref"],False)
        accounted[label]+=1

    for scope in index["scopes"]:
        book=checked(index["sources"][prefix+"evidence/"+scope+".json.gz"])
        for ref in book["pins"]:
            obj=checked(ref)
            path=ref["path"].replace("\\","/").split("/night/")[1]
            if path.startswith("study/"):
                for meta in obj["files"]:
                    seq=checked(meta)
                    for j,receipt in enumerate(seq["receipts"]):
                        t=checked(receipt)
                        assert t["index"]==j and t["arm"]==seq["method"] and t["seed"]==seq["seed"]
                        checked(t["file"],False)
                        if t["status"] in ("Victory","Death"):
                            accounted[scope+"-archive"]+=1
                        else:
                            sizes["unresolved"]+=1
            elif path.startswith("witness/"):
                for success in obj["rows"]:
                    checked(checked(success)["evidence"],False)
                    accounted[scope+"-cold"]+=1
            elif scope=="companion":
                if "receipts" in obj:
                    for group in obj["receipts"].values():
                        for receipt in group:
                            chain("companion-controls",receipt)
            elif scope=="tactical":
                for pair in obj["refs"]:
                    for trial in checked(pair)["pair"]:
                        checked(trial["ref"],False)
                        accounted["tactical-"+str(trial["level"])]+=1
            elif scope=="standard":
                for receipt in obj["refs"]:
                    data=checked(receipt)
                    checked(data["payload"],False)
                    accounted[scope]+=len(data["rows"])
            elif scope in ("growth","fixed","future"):
                name=scope+"-"+path.split("/")[1]
                for group in obj["scores" if scope=="growth" else "results"].values():
                    for receipt in group["refs"]:
                        chain(name,receipt)
            else:
                name=scope+"-"+path.split("/")[1].split(".")[0] if scope=="reserve" else scope
                for receipt in obj["refs"]:
                    chain(name,receipt)
        print("OK:",scope,len(touched),"files so far",flush=True)
    assert set(accounted)<={r["scope"] for r in rows}
    assert sizes["unresolved"]==sum(int(r["unresolved"]) for r in rows)
    for r in rows:
        assert accounted[r["scope"]]==int(r["n"]),r["scope"]
    print("OK:",len(touched),"unique files",sum(accounted.values()),"valid records",dict(sizes))
