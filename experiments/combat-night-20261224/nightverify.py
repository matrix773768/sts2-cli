"""Read-only verifier. Independent byte inventory, package comparison, deployment pins and sealed NTFS partition check.
After a later authorized retention change, a missing-input failure must remain explicit."""
from nbase import *
import zipfile,csv,concurrent.futures,hashlib
def digest(path):
    h=hashlib.sha256()
    with path.open('rb')as f:
        for b in iter(lambda:f.read(1024**2),b''):h.update(b)
    return h.hexdigest()
def enumerate_files(p):
    for parent,dirs,names in os.walk(p,followlinks=False):
        assert not Path(parent).lstat().st_file_attributes&1024
        for item in dirs+names:assert not (Path(parent)/item).lstat().st_file_attributes&1024
        for name in names:yield Path(parent)/name
def confirm(work):
    path,size,expected=work
    assert path.is_file()and path.stat().st_size==size and digest(path)==expected,path
    return size
def run(mode='full'):
    import s3release as storage
    assert mode in ('full','sample','light')
    receipt=HOME/'HANDOFF-RECEIPT.json';seal=D/'SEAL.json'
    manifest=HOME/'assets.json.gz';info=T/'closed.json'
    proof=read(receipt);book=read(seal);payload=book['artifacts']
    assert digest(seal)==proof['seal']and digest(info)==book['night']==proof['experiment']
    archive=HOME/proof['file'];assert archive.parent==HOME
    assert digest(archive)==proof['sha256']and archive.stat().st_size==proof['bytes']
    local={p.relative_to(R).as_posix():p for d in [H,D]for p in enumerate_files(d)}
    local['docs/storage-3-results.md']=R/'docs/storage-3-results.md'
    assert len(local)==len(payload)+1==proof['items']
    with zipfile.ZipFile(archive)as z:
        assert len(z.namelist())==len(local)and set(z.namelist())==set(local)
        for q,p in local.items():
            b=z.read(q)
            assert p.read_bytes()==b
            assert hashlib.sha256(b).hexdigest()==(proof['seal']if p==seal else payload[q])
    print('light',len(local),archive.stat().st_size,proof['sha256'],digest(receipt),flush=True)
    if mode=='light':return
    summary=read(D/'HEALTH.json');closed=read(info)
    assert digest(D/'HEALTH.json')==closed['audit']
    assert summary['proof']==closed['readers']
    assert digest(manifest)==closed['artifacts']==book['external']
    assert digest(D/'JOBS.csv')==summary['journal']
    private=read(manifest)
    assert len(private)==closed['count']and sum(n for _,n,_ in private)==closed['logical']
    omit={manifest,archive,receipt,info}
    existing={p.relative_to(HOME).as_posix() for p in enumerate_files(HOME)if p not in omit}
    required={name for name,_,_ in private}
    assert required<=existing and len(required)==len(private)
    # Later authorizations use a NEW namespace. Permit additions only there, never
    # changes to the bytes (including the original f3hit/f3miss) or missing paths.
    added=existing-required
    assert all(name.startswith('extensions/') and (HOME/name).resolve()==HOME/name for name in added)
    if added:print('later extensions excluded',len(added),flush=True)
    audit=[]
    for name,size,h in private:
        assert HOME in (HOME/name).resolve().parents
        if mode=='full'or name.endswith(('.json','.csv','.jsonl','.rs','.py','.exe'))or int(h[:8],16)%128==0:
            audit.append((HOME/name,size,h))
        else:assert (HOME/name).stat().st_size==size
    bytes_read=0
    with concurrent.futures.ThreadPoolExecutor(4)as pool:
        for i,q in enumerate(pool.map(confirm,audit)):
            bytes_read+=q
            if i%24000==0:print('verified',i,len(audit),now(),flush=True)
    lines=[]
    with (D/'JOBS.csv').open(encoding='utf-8-sig')as f:
        for v in csv.DictReader(f):
            log=HOME/v['file']
            assert log.parent in (HOME/'meter',HOME/'extensions/meter')
            assert digest(log)==v['digest']
            raw0=orjson.loads(log.read_bytes().splitlines()[-1])
            assert raw0['drained']and not raw0['active']and int(v['exit'])==raw0['exit']
            lines.append(v)
    assert len(lines)==summary['cost']['jobs']and not summary['cost']['final_active']
    assert summary['wake']['mode']=='released'
    assert summary['cost']['min_free']>=70000000000
    assert len(read(U/'snapshots/n32768.gz')['worlds'])==32768
    assert digest(U/'snapshots/n32768.gz')==summary['sources']['trained']['n32768']['digest']
    assert all(digest(A/k)==h for k,h in summary['sources']['weights'].items())
    assert digest(R/'configs/rep-battle-official.json')==summary['sources']['official']
    assert fh(T/'root-freeze.json')==digest(D/'FINAL-LOCK.json')==closed['study']
    assert digest(storage.S/'closed.json')==read(D/'storage/receipt.json')['external']
    assert storage.measure()==proof['before_this_receipt']['cleanup_assets']
    footprint=storage.count([storage.S,HOME,H,D,R/'docs/storage-3-results.md'])
    if added:
        preserved=storage.count([storage.S,H,D,R/'docs/storage-3-results.md',*(HOME/name for name in required),*omit])
        assert preserved<=footprint
        print('later physical charge',footprint-preserved,flush=True)
        footprint=preserved
    post=storage.count([receipt]);assert footprint==post+proof['before_this_receipt']['accounted']
    gross=read(D/'storage/receipt.json')['gross'];net=gross-footprint
    assert net==proof['before_this_receipt']['whole_net']-post
    free=health()['free'];print(mode,'entries',len(required),'hashed',len(audit),bytes_read,'jobs',len(lines),
       'charge',footprint,'net',net,'experiments',footprint-storage.measure(),
       'receipt',post,'free',free,'delta',free-BEGIN['disk']['free'],'residual',free-BEGIN['disk']['free']-net,flush=True)
if __name__=='__main__':run(*sys.argv[1:])
