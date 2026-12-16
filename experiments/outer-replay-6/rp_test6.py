"""Read published samples only. Mismatched keys, actors, provenance and state must fail."""
from domain6 import *
from rp_assay6 import (binding,result_check,query,endpoint,checked,put5)
from rp_batch6 import identity
from rp_check4 import tests
from rp_marks import check as boss_tests
from copy import deepcopy

def refuse(name,fn):
    try:
        fn()
    except (AssertionError,ValueError,KeyError,IndexError):
        return name
    raise AssertionError('mutation accepted: '+name)

def probe():
    tests()
    boss_tests()
    sample=read(JOB/'audit/held.json.gz')['records'][0]
    u=checked(sample['seed'])
    q=sample['seq']
    receipt=read(open_pin(sample['receipt']))
    payload=read(open_pin(sample['payload']))
    x=next(t for t in payload['samples'] if t['label']['profile'].get('b_verified',0))
    p=x['proof']
    s=endpoint(u,q)
    k=x['label']['actor']
    req=p['query']
    binding(u,q,p['entry'],req)
    result_check(p,x['offers'],k,s)
    no=[]
    for field in ('deck','instances','native_counters','gold','potions','max'):
        fake=deepcopy(p['entry'])
        value=fake['source'][field]
        if isinstance(value,list):
            value.append('mismatch')
        else:
            fake['source'][field]+=1
        no.append(refuse(field,lambda:binding(u,q,fake,req)))
    no.append(refuse('battle',lambda:binding(u,q,p['entry'],dict(req,key=req['key']+1))))
    no.append(refuse('actor',lambda:result_check(p,x['offers'],k+1,s)))
    no.append(refuse('illegal',lambda:query(u,[4],req['enc'],0,'check')))
    no.append(refuse('wrong order',lambda:binding(u,[(i+1)%4 for i in q],p['entry'],req)))
    spec=identity(u,q,'confirm',16)
    assert spec==payload['spec']==receipt['spec']
    stale=deepcopy(u)
    stale['tape'][0]+=1
    assert identity(stale,q,'confirm',16)!=spec
    stale=deepcopy(u)
    stale['start']['deck'].reverse()
    assert identity(stale,q,'confirm',16)!=spec
    assert identity(u,q,'discover',16)['keys']!=spec['keys']
    print(no,put5(JOB/'audit/negative.json',dict(admitted=0,rejected=no,cache=['prefix','deck order','namespace'],
        sample=sample['receipt'])))

if __name__=='__main__':
    probe()
