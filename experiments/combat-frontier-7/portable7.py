"""Verify a fresh consumer of the frozen panel without writing to the original.
Run after replay7.py seals its own fresh area and after clearing F7_SPACE."""
from hub7 import *
from truth7 import semantic
import archive7 as store
def check(area='reader7'):
    assert not g and area.isidentifier()and area.lower()!='run01'
    base=H.parent/area
    root=W.parent/(W.name+'-'+area)
    plan=checkpins('FROZEN')
    seal=get(D/'CLOSED.json')
    for parent,receipt in zip((W,H),seal,strict=True):
        assert receipt['marker']==digest(parent/'closed.json')
        assert receipt['evidence']==digest(parent/'evidence.sha256')
        assert receipt['freeze']==digest(D/'FROZEN.json')
    arms=[k for k in plan['arms']if k not in ('P','T')]
    roster=panel('locked')
    rows=get(base/'run.json')
    count=len(arms)*len(roster)
    marks={}
    for p in [base,root]:
        closed=get(p/'closed.json')
        assert closed['count']==count and closed['host']==digest(base/'run.json')
        assert closed['checksum']==digest(p/'evidence.sha256')
        info=store.contents(p)
        assert closed['bytes']==sum(b for f,b in info)and len(info)==closed['files']
        assert store.hashblock(p,[f for f,b in info])==(p/'evidence.sha256').read_bytes()
        marks[p.name]=dict(closed,marker=digest(p/'closed.json'))
    assert not rows['identity']['denied']and rows['identity']['control']==dict(binary=1,entry=3,records=1)
    assert rows['source']==digest(H/'locked.gz')and rows['mode']=='rebuild'
    assert rows['params']=={a:plan['versions'][a]for a in arms}
    built=base/'build/replay'
    assert digest(built/'f5.exe')==get(built/'pin.json')['sha']
    assert digest(built/'input.json')==get(built/'pin.json')['input']
    inputs=get(built/'input.json')['inputs']
    assert inputs==get(H/'clean/cold7/input.json')['inputs']
    for f,h in inputs.items():assert h==digest(built/'src'/f)
    assert len(rows['results'])==count
    assert [(r['id'],a)for r,b in roster for a in arms]==[(t[0],t[1])for t in rows['results']]
    expected={(q['id'],q['mode']):q for q in get(H/'jobs/nativeFinal_0_0.json')['results']}
    tally=defaultdict(Counter)
    aggregate=hashlib.sha256()
    for j,(r,b)in enumerate(roster):
        for m in arms:
            k=r['id'];z=get(root/'battles'/m/(k+'.gz'))
            q=expected[k,m]
            assert z['case']==r and z['b']==b and z['mode']==m and not z.get('offline')
            h=sig(semantic(z))
            assert h==q['digest'],(k,m)
            aggregate.update(bytes.fromhex(h))
            live=z['result']['world'];s=live['settled'][0]
            assert s['hp']==q['hp']and bool(s['win'])==(q['hp']>0)
            assert len(live['tape'])==q['n']and len(live['search_log'])==q['metrics']['roots']
            tally[m].update(n=1,wins=int(s['win']),life=s['hp'],steps=len(live['tape']),roots=len(live['search_log']))
        if not j%40:print('reproduced',j,flush=True)
    elapsed=rows['finish']['elapsed']-rows['start']['elapsed']
    mark=dict(tag=area,sample=count,scope='fresh build, fixed roster only, no new outcomes',
        source=digest(X/'replay7.py'),checker=digest(X/'portable7.py'),roster=rows['source'],marks=marks,seconds=elapsed,
        began=rows['start'],end=rows['finish'],digest=aggregate.hexdigest(),binary=get(built/'pin.json'),engines=tally)
    store.record(D/'PORTABLE.json',mark)
    print('verified',count,elapsed,aggregate.hexdigest())
if __name__=='__main__':check(*sys.argv[1:])
