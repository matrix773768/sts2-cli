"""Pilot sentinels. Mutations here are in memory only."""
from learn_si import *
import arena
def run():
    safe();p=path('pilot',1);q=path('pilot',2);proof=read(p/'certified.json')
    src=load(proof['proof'][W]);w2=load(read(q/'certified.json')['proof'][W])
    name=tag('S',1,TRAIN[0]);branch=load(read(q/'certified.json')['proof'][name])
    expect=done('pilot',1)['final'][name]['stamp']['hash']
    measured=0;changed=0;neg=[]
    for x,y,z in zip(src,w2,branch,strict=True):
        assert x['root']==y['root']==z['root'] and x['status']==y['status']=='FULL'
        a,b=[load(r['packet'])['a'] for r in [x,y]]
        arena.equivalent(a,b)
        assert a['proof']==b['proof'] and a['lanes']==b['lanes']
        if z['status']=='FULL':
            assert z['hash']==expect!=x['hash']
            measured+=bool(z['nested'] and z['det']);changed+=int(z['tape']!=y['tape'])
        for _,c in a['world']['settled'][0]['cs']:assert public_only(c)
    assert measured and changed
    def reject(label,f):
        try:f()
        except (AssertionError,KeyError,ValueError):neg.append(label);return
        raise AssertionError(label)
    t=order('pilot',1)[0];r=src[0]
    reject('old_work',lambda:inside(CD/'work'))
    reject('sibling',lambda:inside(Z/'work/../../other'))
    reject('producer',lambda:lineage(t,r,1,name,expect))
    reject('generation',lambda:lineage(t,r,2,W,WEIGHT['hash']))
    reject('stale_version',lambda:lineage(t,r,1,W,expect))
    reject('wrong_hash',lambda:open_pin(dict(r['packet'],sha256='a'*64)))
    reject('hidden',lambda:public_only(dict(c,hidden_rng=123)))
    test=torch.nn.Linear(2,1)
    reject('removed_opt',lambda:fingerprint(test,torch.optim.AdamW(test.parameters()),rng(TRAIN[0]),256))
    prior=load(pin(CD/'two/worlds/76080b2fefeca631d28b.json.gz'))['answer']
    bad=[h for l in prior['info']['b_receipts'] for h in l['samples'] if not h['verified']]
    assert len(bad)==4 and all(v['rejected_public_fields']==['top'] for v in bad)
    def check(a):assert all(h['verified'] for l in a['info']['b_receipts'] for h in l['samples'])
    reject('wrong_top',lambda:check(prior))
    for i in (1,2):assert read(path('pilot',i)/'gradient.json')['source']==pin(path('pilot',i)/'learn.json')
    assert read(q/'gradient.json')['resumed']
    print(put(Z/'tested.json',dict(neg=neg,identical=len(src),changed=changed,refreshed_outer_inner=measured,
        quarantined=[v['entry'] for v in branch if v['status']!='FULL'],reverse=pin(Z/'pilot/reverse.json'))))
if __name__=='__main__':run()
