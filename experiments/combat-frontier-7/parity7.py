"""Replay-only check against the actual frozen F6 executable. Original F7 data stay sealed."""
from hub7 import *
import truth7,archive7
from verify_f6 import business
def main(tag='baseline7'):
    assert not g and tag.isidentifier()and tag.startswith('baseline')
    host=H.parent/tag;data=W.parent/(W.name+'-'+tag)
    reference=H6/'clean/cold1'
    pin=get(reference/'pin.json')
    assert digest(reference/'f5.exe')==pin['sha']=='a3c875985ec6794686072d53a9f6869d85a997b3393bd7cd45885a06dab92194'
    plan=checkpins('FROZEN')
    bank={(v['id'],v['mode']):v for v in get(H/'jobs/nativeFinal_0_0.json')['results']}
    results={}
    for block,n in [('oldPilot',4),('original',337)]:
        summary=get(host/'jobs'/(block+'0.json'));identity=summary['identity']
        assert identity['binary']['sha256']==pin['sha']and A/identity['binary']['path']==reference/'f5.exe'
        assert identity['control']==dict(records=1,binary=1,entry=3)and not identity['denied']
        batch=panel('locked')[:n]
        assert summary['ids']==[r['id']for r,b in batch]and summary['arms']=={'N':plan['versions']['N'],'C':plan['versions']['C']}
        totals=defaultdict(Counter);digestAll=hashlib.sha256()
        for j,(r,b)in enumerate(batch):
            for m in ('N','C'):
                k=r['id']
                z=get(data/block/m/(k+'.gz'))
                y=get(W/'final'/m/(k+'.gz'))
                assert z['case']==r and b==z['b'] and z['mode']==m and not z['offline']
                original=business(z);current=business(y)
                assert original==current,(k,m,compare.delta(original,current))
                assert sig(truth7.semantic(z))==bank[k,m]['digest']
                digestAll.update(bytes.fromhex(sig(original)))
                w=z['result']['world']
                totals[m].update(fights=1,hp=w['settled'][0]['hp'],moves=len(w['tape']),roots=len(w['search_log']),
                    changes=sum(l.get('f6',{}).get('pick',0)>0 for l in w['search_log']))
            if not j%75:print(block,j,flush=True)
        results[block]=dict(byArm=totals,digest=digestAll.hexdigest())
    checks=[X/'parity7.py',reference/'pin.json',reference/'f5.exe']
    for root in (host,data):
        listing=archive7.contents(root)
        archive7.put(root/'evidence.sha256',archive7.hashblock(root,[f for f,n in listing]))
        checks.extend([root/'evidence.sha256',root/'closed.json'])
        archive7.record(root/'closed.json',dict(files=len(listing),bytes=sum(t for p,t in listing),
            manifest=digest(root/'evidence.sha256'),registry=results['original']['digest']))
    archive7.record(D/'DIRECT_F6.json',dict(label=tag,study='F6 binary identity on the same fixed roster after sealing F7',
             full=results,files={k.relative_to(R.parent).as_posix():digest(k)for k in checks}))
    print(results['original'])
if __name__=='__main__':main(*sys.argv[1:])
