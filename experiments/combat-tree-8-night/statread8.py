"""Independent in-memory disk review. No native launches and no new trial work."""
from coldread8 import settlement,branches
from blind8 import *
from post8 import check_light,receipt
def inspect():
    fr=locked();items=entries();t0=time.time()
    pin=digest(OUT/'freeze.json');c=Counter();traces=defaultdict(Counter);out=[]
    for d in items:
        k=d['slot'];arms={};previous=None;root=None
        if k%128==0:check_light()
        for a in d['play']:
            path=OUT/arm_file(d,a);issue=get(mark(d,a))
            assert issue['lock']==pin and issue['slot']==k and issue['arm']==a
            data=path.read_bytes();p=orjson.loads(gzip.decompress(data))
            assert fr['at']<=issue['at']<=p['at']
            if previous:assert previous<=issue['at']
            previous=issue['at']
            assert p['slot']==k and p['arm']==a and p['donor']==d['donor']and p['id']==d['id']
            arms[a]=[p['status'],sha(data)]
            if p['status']!='FULL':
                assert p['status']==p['result']['gap'];continue
            x=p['result']
            o=settlement(x);branches(x,c)
            assert x['arm']==a and x['whole']>0 and x['proof_time']>0
            shared=(p['public'],p['enc'],p['start_hp'],x['projection'][0],x['proof']['trace']['world'],o)
            assert root is None or shared==root
            root=shared
            s=traces[a];s.update(full=1,won=int(x['won']),paid=x['paid'],actions=len(x['tape']),hp=x['settled'],drink=x['drink'],discard=x['discard'])
            assert len(x['projection'])==len(x['tape'])+1
            if d['source']=='eb':assert p['public']==d['public']
            else:assert p['public']==x['projection'][0]
        out.append(arms)
        if k%512==511:info('independent disk',k+1)
    info('disk',traces,c)
    receipt('review/disk.gz',orjson.dumps(dict(pin=pin,totals=c,arms=traces,rows=out,at=now(),seconds=time.time()-t0)))
if __name__=='__main__':inspect()
