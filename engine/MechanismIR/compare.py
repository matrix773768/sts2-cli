"""Compare regenerated offline assets by entity instead of by row number."""
import gzip
import json
from pathlib import Path
import sys

def read(path):
    return json.loads(gzip.decompress(path.read_bytes()) if path.suffix==".gz" else path.read_bytes())

def differences(old,new):
    return {k:[old.get(k),new.get(k)] for k in sorted(set(old)|set(new)) if old.get(k)!=new.get(k)}

if __name__=="__main__":
    old,new=map(Path,sys.argv[1:])
    for file,field in [("catalog.json","cards"),("mechanisms.json.gz","entities"),("static.json","cards")]:
        a,b=read(old/file),read(new/file)
        print(json.dumps(dict(asset=file,old_source=a["source"],new_source=b["source"],
            changed=list(differences(a[field],b[field])))))
