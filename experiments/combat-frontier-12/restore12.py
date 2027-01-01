"""Read-only cold verification, including after sealing. No inference writes to the archive."""
from lab12 import *
from checks12 import exercise
import shutil
import tempfile
import types
def verify_header(key,folder,head,expected,version):
    if key!='KB_120_full' or version!=12 or head!='Plan':raise ValueError('wrong head or version')
    if digest(folder/'value.pt')!=expected or read(folder/'run.json')['sha']!=expected:raise ValueError('weights')
    return expected
def restore():
    guard(False)
    f=read(W/'confirmed.json')
    for code,h in f['code'].items():assert digest(E/code)==h
    assert f['dev']['evidence/beta.json']==digest(W/'evidence/beta.json')
    key='KB_120_full';params=[key,W/'models'/key,'Plan',f['weights'][key],12]
    negatives={}
    for i,v,k in [(0,'K0_120_full','wrong_family'),(1,W/'models/absent','missing'),(2,'TREE10','wrong_head'),(3,'0'*64,'tampered'),(4,11,'stale')]:
        q=params.copy();q[i]=v
        negatives[k]=exercise(verify_header,q,params)
    import source11 as src
    home=old.H.parents[1]/'combat-frontier-12'/'first'
    # Mount only a fresh host spool. Import the same public model and evaluation path.
    with tempfile.TemporaryDirectory(prefix='f12_verify_',dir=home.parent)as tmp:
        target=Path(tmp)
        for n in ['input.json','pin.json','f5.exe']:
            path=home/'build/f8'/n
            assert digest(path)==digest(old.H/'build/f8'/n)
            dest=target/'build/f8'/n
            dest.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(path,dest)
            assert digest(dest)==digest(path)
        for mod in (src.h.old,src.h.host5,src.h.host6):
            # W is the protected research root. Only the isolated driver may use HOST.
            mod.HOST=target;mod.W=W
        backend=types.ModuleType('isolate12')
        backend.HOME=target
        sys.modules['isolate12']=backend
        import runtime12 as rt
        rt.init(['B12','E12'])
        r,b=read(W/'panels/pilot.gz')[0]
        panel=read(W/f"natural/dev/{r['id']}.gz")
        board=[x['c']for x in panel['records']]
        reader=rt.a.engines['E12']
        deck=b['public']['deck']
        left=reader.prices(board,deck,1)
        reader.reset();right=reader.prices(board[::-1],deck,1)[::-1]
        err=max(abs(u-v)for u,v in zip(left,right))
        assert err<.0002
        with closing(rt.connect())as host:
            raw=rt.play(host,b,'E12')
            assert not host.identity()['denied']
        rec=dict(artifact=f['weights'][key],evidence=f['dev']['evidence/beta.json'],version=12,rejected=negatives,
            battle=r['id'],end=raw['world']['settled'][0]['hp'],updates=len(raw['updates']),
            tape=sig(raw['world']['tape']),reverse=err,signature=sign(raw))
        print('result12 '+json.dumps(rec))
def sign(raw):
    return sig([[raw['world'][k]for k in ('tape','settled','status','audit_root_public')],raw['updates']])
def verify():
    out=subprocess.check_output([sys.executable,'-B',__file__,'cold'],cwd=E,text=True)
    rec=json.loads(next(x[9:]for x in out.splitlines()if x.startswith('result12 ')))
    assert rec['signature']==sign(read(W/f"pricepilot/E12/{rec['battle']}.gz")['result'])
    if (W/'review/restore.json').exists():assert rec==read(W/'review/restore.json')
    else:save(W/'review/restore.json',rec)
    print(rec['battle'],rec['end'],rec['updates'],rec['reverse'],sorted(rec['rejected']))
if __name__=='__main__':restore()if sys.argv[1:] else verify()
