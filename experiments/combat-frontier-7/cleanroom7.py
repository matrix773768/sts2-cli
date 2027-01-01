"""Offline comparator, run only when all isolated hosts have exited."""
from hub7 import *
import archive7 as store
from truth7 import semantic
def run():
    items={};seen=[];rows=[]
    for tag in ('try7a','try7b','try7c'):
        host=H.parent/tag
        area=W.parent/(W.name+'-'+tag)
        for path in (host,area):
            stamp=get(path/'closed.json')
            seen.extend([path/'closed.json',path/'evidence.sha256'])
            listing=store.contents(path)
            assert stamp['files']==len(listing)and stamp['bytes']==sum(q for p,q in listing)
            assert digest(path/'evidence.sha256')==stamp['checksum']
            assert digest(host/'run.json')==stamp['host']
            assert store.hashblock(path,[p for p,q in listing])==(path/'evidence.sha256').read_bytes()
        y=get(host/'run.json')
        assert not y['identity']['denied'] and y['source']==digest(H/'scout.gz')
        assert y['mode']==('copy'if tag=='try7b'else'rebuild')
        assert len(y['results'])==24
        for k,b in panel('scout'):
            for arm in ('C','Fast','Plan'):
                c=k['id']
                z=get(area/'battles'/arm/(c+'.gz'))
                assert z['case']==k and z['b']==b and z['mode']==arm
                x=semantic(z);q=sig(x)
                assert items.setdefault((arm,c),q)==q
                rows.append(dict(tag=tag,mode=y['mode'],id=c,cell=k['cell'],arm=arm,
                    settled=z['result']['world']['settled'][0]['hp'],digest=q))
        print(tag,stamp['count'],y['mode'],y['finish']['elapsed']-y['start']['elapsed'],len(items),flush=True)
    table('REBUILT',rows)
    log(H/'client.json',dict(verified={p.relative_to(R.parent).as_posix():digest(p)for p in seen},
        source=digest(X/'replay7.py'),entries=len(rows),individual=len(items),incident=digest(H/'failures/replay7.json')))
if __name__=='__main__':run()
