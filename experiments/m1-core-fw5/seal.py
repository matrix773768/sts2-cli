"""Seal the deployed collector and the actual assembly sources used to build it."""
from pathlib import Path
import hashlib,json,zipfile
D=Path(__file__).resolve().parent
world=D.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    build=world/'fw5-build'
    binary=build/'target/release/fw5.exe'
    assert sha(binary)==json.loads((D/'frozen.json').read_text())['engine']
    lib=build/'spire-engine/src'
    parts={'fw5.exe':binary}
    for name in ('setup.rs','environment.rs','lib.rs','bin/fw5.rs','bin/fw4_features.inc','bin/fw4_rest.inc'):
        parts['src/'+name]=lib/name
    with zipfile.ZipFile(D/'runtime.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,p in parts.items():z.write(p,name)
    ids={name:sha(p) for name,p in parts.items()}
    ids['runtime.zip']=sha(D/'runtime.zip')
    (D/'runtime.json').write_text(json.dumps(ids,indent=1)+'\n',encoding='utf8')
if __name__=='__main__':main()
