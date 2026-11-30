from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
W=D.parents[2]
def source_digest(path):
    files=sorted(path.rglob('*.rs'))
    h=hashlib.sha256()
    for f in files:
        h.update(f.relative_to(path).as_posix().encode()+b'\0')
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return dict(files=len(files),sha256=h.hexdigest())
def main():
    names=['fw1-build/pin-verification','fw1-build','fw4a-build','fw5-build']
    trees={n:source_digest(W/n/'crates') for n in names}
    assert trees['fw1-build']==trees['fw4a-build']==trees['fw5-build']
    per={}
    for c in ('sts2-core','sts2-content'):
        per[c]={n:source_digest(W/n/'crates'/c/'src') for n in names}
        assert len({r['sha256'] for r in per[c].values()})==1
    (D/'upstream.json').write_text(json.dumps(dict(crates=trees,source=per),indent=1))
if __name__=='__main__':main()
