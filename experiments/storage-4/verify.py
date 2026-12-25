"""Read-only STORAGE-4 local receipts and replacement reader, Python 3.10+."""
import argparse, gzip, hashlib, json, os, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] if HERE.parent.name == 'experiments' else HERE.parent
STORE = ROOT / 'storage-4'
def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for b in iter(lambda: stream.read(1048576), b''):
            h.update(b)
    return h.hexdigest()
def read(p):
    with (gzip.open if p.suffix == '.gz' else open)(p, 'rb') as f:
        return json.load(f)
def safe(root, k):
    assert k and not set(k) & set('\\:*?\0') and not any(v in ('', '.', '..') or v.endswith((' ','.')) for v in k.split('/'))
    p = root / k
    assert p.resolve().is_relative_to(root.resolve())
    return p
def proof():
    rec = read(HERE/'receipt.json')
    assert sha(STORE/'closed.json') == rec['seal']
    return rec, read(STORE/'closed.json')
def pinned(seal, k):
    p = safe(STORE, k)
    assert sha(p) == seal['pins'][k], k
    return read(p)
def lookup(name, old_sha256=None, payload=False):
    """Given an exact project-relative name, resolve a paid item or a compressed file."""
    _, seal = proof()
    paid = pinned(seal, 'paid.gz')
    if name not in paid:
        x, y, area, lane, i, j, kind = pinned(seal, 'compressed.gz')[name]
        assert x[0] == y[0] == name and x[11] == y[11]
        if old_sha256 is not None and old_sha256 != x[11]: raise ValueError('old SHA-256 mismatch')
        assert sha(safe(ROOT, name)) == y[11]
        return dict(original=x, current=y, kind=kind, receipt=f'{area}/{lane}/{i:05d}-receipt.gz', index=j)
    r, stage, i, j = paid[name]
    if old_sha256 is not None and old_sha256 != r[11]: raise ValueError('old SHA-256 mismatch')
    file = f'{stage}/{i:05d}-receipt.gz'
    rec = pinned(seal, file)
    intent = f'{stage}/{i:05d}-intent.gz'
    assert rec['intent'] == seal['pins'][intent] and j in rec['done'] and not rec['unresolved']
    row, ref, loss = pinned(seal, intent)['spec']['entries'][j]
    assert r == row and r[0] == name
    item = dict(original=r, receipt=file, index=j, retained=ref, irreversible_loss=loss)
    if 'table' in ref:
        f = safe(ROOT, ref['table'])
        assert sha(f) == ref['hash']
        with gzip.open(f,'rb') as stream:
            line = next(t for pos, t in enumerate(stream) if pos == ref['line'])
        entry = json.loads(line)
        assert entry[:2] == [name, r[11]]
        if 'row' in ref: assert hashlib.sha256(line.rstrip(b'\r\n')).hexdigest() == ref['row']
        if payload: item['payload'] = entry[-1]
    if 'retained' in ref:
        src = safe(ROOT,ref['retained'])
        assert sha(src) == ref['retained_hash']
        if payload and stage == 'perf': item['payload'] = read(src)
    if 'receipt' in ref: assert sha(safe(ROOT,ref['ticket'])) == ref['receipt']
    if 'record' in ref: assert sha(safe(ROOT,ref['record'])) == ref['sha']
    for k,h in ref.get('runtime',{}).items(): assert sha(safe(ROOT,k)) == h
    return item
def verify(full=False):
    rec, seal = proof()
    for key,h in rec['delivery'].items():
        assert sha(safe(ROOT,key)) == h, key
    def hashes(base,items):
        def matching(pair):
            key,h=pair
            assert sha(safe(base,key))==h,key
        with ThreadPoolExecutor(4)as pool:
            for _ in pool.map(matching,items):pass
    if full:hashes(STORE,seal['pins'].items())
    begin, end = [pinned(seal,x+'-units.gz')['stats'] for x in ('begin','end')]
    diff = pinned(seal,'reconciled.json')
    assert not diff['pending'] and not diff['unexplained']
    paid = pinned(seal,'paid.gz')
    lossless = pinned(seal,'compressed.gz')
    assert not paid.keys() & lossless.keys()
    assert len(set(tuple(i[0][1:3]) for d in (paid, lossless) for i in d.values())) == len(paid)+len(lossless)
    tables={}; witnesses={}; n=gross=0
    for stage in pinned(seal,'ledger.json')['stages']:
        plan = pinned(seal,stage+'/plan.gz')
        done = pinned(seal,stage+'/finished.json')
        check = pinned(seal,stage+'/checked.json')
        assert check['finished']==seal['pins'][stage+'/finished.json']
        assert done['plan']==seal['pins'][stage+'/plan.gz']
        a=b=0
        for i,(entries,h) in enumerate(zip(plan['groups'],done['receipts'],strict=True)):
            q=f'{stage}/{i:05d}-receipt.gz'
            intent=f'{stage}/{i:05d}-intent.gz'
            bill=pinned(seal,q)
            assert seal['pins'][q]==h and not bill['unresolved']
            assert bill['intent']==seal['pins'][intent]
            spec=pinned(seal,intent)['spec']
            assert spec['entries']==entries and spec['plan']==done['plan']
            assert sorted(bill['done']+[t[0] for t in bill['skips']])==list(range(len(entries)))
            assert sum(entries[j][0][5] for j in bill['done'])==bill['allocated']
            for j in bill['done']:
                r,x,l=entries[j]
                assert l and x and paid[r[0]]==[r,stage,i,j]
                if full:
                    assert r[0].startswith('sts2-assets/experiment-logs/') and '..' not in r[0].split('/')
                    try:os.lstat(ROOT/r[0])
                    except FileNotFoundError:pass
                    else:raise RuntimeError(r[0])
                    if 'table' in x: tables[x['table']]=x['hash']
                    if 'record' in x: witnesses[x['record']]=x['sha']
                    if 'retained' in x: witnesses[x['retained']]=x['retained_hash']
                    if 'receipt' in x: witnesses[x['ticket']]=x['receipt']
                    witnesses.update(x.get('runtime',{}))
                a+=1;b+=r[5]
        assert a==done['n']==check['n'] and b==done['allocated']==check['gross']
        witnesses.update(plan['witness'])
        n+=a;gross+=b
    assert n==len(paid)==begin['names']-end['names']
    savings=m=0
    for path in pinned(seal,'ledger.json')['stats']:
        done=pinned(seal,path+'/done.json')
        assert pinned(seal,path+'/verified.json')['done']==seal['pins'][path+'/done.json']
        a=b=0
        for i in range(done['groups']):
            q=f'{path}/{i:05d}-receipt.gz'
            t=f'{path}/{i:05d}-intent.gz'
            bill=pinned(seal,q)
            assert bill['intent']==seal['pins'][t]
            batch=0
            for j,((kind,r),v) in enumerate(zip(pinned(seal,t)['rows'],bill['rows'],strict=True)):
                assert r[:5]==v[:5] and r[7:]==v[7:]
                assert lossless[r[0]]==[r,v,*path.split('/'),i,j,kind]
                batch+=r[5]-v[5];a+=1
            assert batch==bill['saving'];b+=batch
        assert a==done['files'] and b==done['saving']
        savings+=b;m+=a
    assert m==len(lossless)
    assert gross==diff['tally']['gross'] and savings==diff['tally']['saved']
    assert gross+savings==begin['physical']-end['physical']
    assert rec['net']==gross+savings-rec['transaction_cost']-rec['delivery_cost']
    assert rec['gap']==max(0,150_000_000_000-rec['net'])
    if full:
        hashes(ROOT,{**tables,**witnesses}.items())
    return dict(paid=n,compressed=m,gross=gross,ntfs=savings,net=rec['net'],gap=rec['gap'],full=full)
if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--full',action='store_true')
    p.add_argument('--lookup')
    p.add_argument('--sha256')
    p.add_argument('--payload',action='store_true')
    a=p.parse_args()
    v=lookup(a.lookup,a.sha256,a.payload) if a.lookup else verify(a.full)
    print(json.dumps(v,ensure_ascii=False))
