"""Verify endpoints exceeding initial maximum against the actual new native maximum."""
from rp_export7 import *

if __name__=='__main__':
    gate(150000000)
    out={}
    pc=fast(OUT/'problems.json.gz')
    obs=fast(OUT/'observations.json.gz')
    search=fast(OUT/'chance.json.gz')
    pc.update(search['examples'])
    obs['chance']=search['data']
    for name,blocks in obs.items():
        for b in blocks:
            t=b['t']
            high=[(i,v) for i,v in enumerate(b['rows']) if v['end']>pc[t['id']]['start']['max']]
            if not high:continue
            path=locations(t)[0]
            assert sha(path)==b['payload']
            raw=fast(path)
            for i,v in high:
                x=raw['records'][i]['proof']
                post=x['after']
                assert x['verified'] and x['actual_proof']['outer_after']==post
                assert x['fight']['win'] and post['max']>=post['hp']==v['end']==x['actual_proof']['hp']
                out[b['payload']+'/'+str(i)]=dict(id=t['id'],before=pc[t['id']]['start']['max'],after=post['max'],
                    hp=post['hp'],fingerprint=sig(post))
    print('raised maxima',len(out))
    put(OUT/'cap_increase.json.gz',out)
