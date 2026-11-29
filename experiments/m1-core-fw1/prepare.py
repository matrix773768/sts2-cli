"""Reassemble pinned INFRA and verify a cached build's library and rules sources."""
import argparse
import hashlib
import io
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
CORE=HERE.parents[1]
PIN='e02ad61da33e1b0f6fdae1fd9cf7f92fd5e27c61'

def main():
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('build',type=Path)
    p.add_argument('--compare',type=Path)
    args=p.parse_args()
    dest=args.build.resolve()
    if dest.exists():raise FileExistsError(dest)
    archive=subprocess.check_output(['git','-C',CORE,'archive','--format=zip',PIN,'engine/SpireEngine'])
    source=dest.parent/(dest.name+'-infra')
    source.mkdir()
    with zipfile.ZipFile(io.BytesIO(archive)) as z:z.extractall(source)
    subprocess.run([sys.executable,'-B',source/'engine/SpireEngine/prepare.py',args.source,dest],check=True)
    bindir=dest/'spire-engine/src/bin'
    bindir.mkdir(exist_ok=True)
    shutil.copyfile(HERE/'fw1.rs',bindir/'fw1.rs')
    shutil.copyfile(HERE/'features.rs',bindir/'fw1_features.inc')
    if args.compare:
        h=hashlib.sha256()
        files=0
        for path in sorted(dest.rglob('*')):
            if not path.is_file():continue
            rel=path.relative_to(dest)
            normalize=lambda b:b.replace(b'\r\n',b'\n')
            data=normalize(path.read_bytes())
            if normalize((args.compare/rel).read_bytes())!=data:raise RuntimeError(str(rel))
            h.update(rel.as_posix().encode()+b'\0'+hashlib.sha256(data).digest())
            files+=1
        print(json.dumps(dict(infra=PIN,matched_files=files,normalized_tree=h.hexdigest())))

if __name__=='__main__':main()
