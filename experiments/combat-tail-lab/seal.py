"""Immutable hashes for this exploratory run. No copying of raw states into Git."""
import gzip
import json
from supervise import HERE, OUT, ROOT
from settle import DEST, write, sha
from publish import load

RECEIPT=DEST/'RECEIPT.json'
INDEX=OUT/'index.json'

def json_bytes(x):
    return (json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode('utf8')

def digest(p,base,lf=False):
    assert p.is_file() and p.resolve().is_relative_to(base.resolve())
    b=p.read_bytes()
    return sha(b.replace(b'\r\n',b'\n')if lf else b)

def collect():
    inputs=json.loads(gzip.decompress((OUT/'public.gz').read_bytes()))
    overall=json.loads((DEST/'SUMMARY.json').read_bytes())
    assert (OUT/'coldE.json').read_bytes()==(OUT/'coldFinal.json').read_bytes()
    post={r['j'] for r in load(DEST/'PANEL.csv') if r['post']=='pass'}
    tested=load(DEST/'MATCHED.csv')
    union=post|{r['j'] for r in tested if 'pass'in {r[k+'_status'] for k in ('full','free','bank')}}
    assert len(post)==89 and union-post=={'241'}
    files=[OUT/'public.gz',*OUT.glob('*.csv'),*OUT.glob('cold*.json')]
    groups={}
    for lock in sorted(OUT.glob('*/lock.json')):
        data=json.loads(lock.read_bytes())
        runs=list(lock.parent.glob('*.gz'))
        assert len(runs)==len(data['entries'])*len(data['argv'][2].split(','))
        files.extend([lock,*runs])
        groups[lock.parent.name]=dict(rows=len(runs),binary=data['binary'])
    logs=sorted(OUT.glob('watch-*.jsonl'))
    free=[]
    peak=[]
    for log in logs:
        cmd,*records=map(json.loads,log.read_bytes().splitlines())
        assert records[0]['phase']=='start' and records[-1]['phase']=='end',log.name
        for rec in records:
            assert rec['decision']=='GO' and not rec['breach']
            for v in rec['minutes'].values():
                free.extend(v['free'].values())
                peak.append(v['peak'])
    files.extend(logs)
    hashes={p.relative_to(OUT).as_posix():digest(p,OUT) for p in files}
    assert len(hashes)==len(files)
    index=json_bytes(hashes)
    local=[p for p in [*HERE.iterdir(),*(HERE/'src').glob('*.rs'),*DEST.iterdir()]
           if p.is_file()and p!=RECEIPT]
    prev=ROOT/'docs/combat-solve-8'
    local.extend([prev/p for p in ('FINAL-CERT.csv','HARD-PRICE.csv','DOMAIN.json')])
    local.extend([HERE.parent/'combat-solve-8/driver/src'/p for p in ('main.rs','tight.rs','roll.rs')])
    public={p.relative_to(ROOT).as_posix():digest(p,ROOT,True) for p in local}
    receipt=dict(base=overall['base'],scope='SOLVE-8 DEV only',lf_sha256=public,
        private_directory='sts2-assets/experiment-logs/combat-tail-lab',private_index_sha256=sha(index),
        pinned_inputs=inputs['pins'],frozen_service=inputs['binary'],
        runs=groups,private_files=len(files),private_bytes=sum(p.stat().st_size for p in files),
        monitors=len(logs),min_available_bytes=min(free),peak_job_bytes=max(peak),
        exploratory_union=len(union),additional_j=sorted(map(int,union-post)),
        final_build=digest(OUT/'target/release/tail-lab.exe',OUT))
    write(INDEX,index)
    write(RECEIPT,json_bytes(receipt))

def check():
    meta=json.loads(RECEIPT.read_bytes())
    for rel,h in meta['lf_sha256'].items():
        assert digest(ROOT/rel,ROOT,True)==h,rel
    assert digest(INDEX,OUT)==meta['private_index_sha256']
    names=json.loads(INDEX.read_bytes())
    assert len(names)==meta['private_files']
    for rel,h in names.items():
        assert digest(OUT/rel,OUT)==h,rel
    print('verified',len(meta['lf_sha256']),len(names),meta['private_bytes'],
          meta['monitors'],meta['min_available_bytes'],meta['peak_job_bytes'])

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    if not RECEIPT.exists():collect()
    check()
