"""Check the original and phase-aware standalone bundles by contents, never mtime."""
from hub7 import *
import archive7 as store
from truth7 import semantic
def check(suffix):
    runs='de'if suffix else'abc'
    expected=(H/'client2.json')if suffix else H/'client.json'
    expected_source=digest(X/'replay7.py')if suffix else get(H/'beforeProtection.json')['sha']
    seen={};recorded={};rows=[]
    for x in runs:
        label='try7'+x
        files=H.parent/label
        area=W.parent/(W.name+'-'+label)
        obj=get(files/'run.json')
        for root in (files,area):
            meta=get(root/'closed.json')
            for p in (root/'evidence.sha256',root/'closed.json'):
                seen[p.relative_to(R.parent).as_posix()]=digest(p)
            assert meta['count']==24 and meta['host']==digest(files/'run.json')
            assert meta['checksum']==digest(root/'evidence.sha256')
            locations=store.contents(root)
            assert (len(locations),sum(n for _,n in locations))==(meta['files'],meta['bytes'])
            assert store.hashblock(root,[p for p,_ in locations])==(root/'evidence.sha256').read_bytes()
        assert obj['source']==digest(H/'scout.gz')and not obj['identity']['denied']
        assert obj['mode']==('copy'if x in 'be'else'rebuild')and len(obj['results'])==24
        for r,b in panel('scout'):
            for arm in ('C','Fast','Plan'):
                k=r['id']
                z=get(area/'battles'/arm/(k+'.gz'))
                assert z['case']==r and z['b']==b and z['mode']==arm
                assert z['cfg'].get('forecast_guard',False)==bool(suffix and arm=='Plan')
                token=sig(semantic(z))
                assert recorded.setdefault((k,arm),token)==token
                rows.append(dict(tag=label,mode=obj['mode'],id=k,cell=r['cell'],arm=arm,
                    settled=z['result']['world']['settled'][0]['hp'],digest=token))
        print(label,obj['mode'],len(recorded),round(obj['finish']['elapsed']-obj['start']['elapsed'],3),flush=True)
    path='DEPLOYED'if suffix else 'REBUILT'
    if not expected.exists():
        assert suffix
        table(path,rows)
        log(expected,dict(verified=seen,source=expected_source,entries=len(rows),individual=len(recorded)))
    saved=get(expected)
    assert saved['verified']==seen and saved['source']==expected_source
    assert read(path)==[{k:str(v)for k,v in x.items()}for x in rows]
if __name__=='__main__':
    if 'all'in sys.argv:check(0)
    check(1)
