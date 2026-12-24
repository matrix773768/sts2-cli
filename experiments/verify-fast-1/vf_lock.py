"""Lock independent inputs without inspecting their performance."""
from common import *
import vf_bench as bench,host,gate
def lock(ft,nt,fp,np):
    # Frozen L: all 128 POR-3 Dfight donors and 256 engineering DATA-1 identities.
    groups=read(T/'input-census.json')['groups']
    fi,fa,ni,na=groups
    assert [len(z) for z in groups]==[8,128,16,256]
    assert len({v['seed'] for g in groups for v in g})==408
    pilot={}
    for tag,lane,dev,accept,n in [(fp,host.FIX,fi,fa,64),(np,host.NAT,ni,na,64)]:
        prior=T/tag;v=bench.validate(prior)
        assert gate.schedule(prior/'b0')[0]==dev
        assert read(prior/'b0/match.json')['match'] and read(prior/'drained.json')['version']==v
        used=sum(f.stat().st_size for f in prior.rglob('*') if f.is_file())
        pilot[lane]=dict(bytes=used,host=read(prior/'drained.json')['host'],seconds=read(prior/'drained.json')['seconds'],
                         version=v,stats={m:read(prior/'b0'/m/'elapsed.json') for m in host.MODES})
    projected=sum(x['bytes']*32 for x in pilot.values())
    head=guard(projected+2e9)
    for tag,prev,lane,dev,accept in [(ft,fp,host.FIX,fi,fa),(nt,np,host.NAT,ni,na)]:
        folder=T/tag
        chunks=[accept[i:i+64] for i in range(0,len(accept),64)]
        # Exact repeat with reversed submission AND mode order, AB / BA.
        groups2=[g for i,part in enumerate(chunks) for g in (part,part)]
        v=bench.plan(folder,lane,groups2,8,'accept')
        assert v==pilot[lane]['version']
        proot=T/prev/'b0'/host.OLD/'main'/str(dev[0]['seed'])/'record.gz'
        put(folder/'warm.json',dict(task=dev[0],signature=read(proot)['items'][2 if lane==host.FIX else 0]['identity']))
        put(folder/'lock.json',dict(tier='L',pilot=pilot,source=fh(T/'input-census.json'),estimate_bytes=projected,
            at=now(),host=head,targets=[.70,.30,.10],version=v,blocks=[fh(folder/f'b{i}'/'issued.json') for i in range(len(groups2))],
            denominators='all issued donors, all fights including final defeat, one natural = one unit',
            rule='matched forward and reverse per 64. Additional balanced reversal if opposed direction or log speed ratio differs by > 0.20. Full benefit reported separately.'))
    print('L',now(),projected,head['free'])
if __name__=='__main__':lock(*sys.argv[1:])
