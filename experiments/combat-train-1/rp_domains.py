from session import *
from rp_register import identity as canon,old_domains,DOMAINS
def allocate():
    identity();guard()
    source=X/'design/partition.json.gz'
    assert pin(source)==read(RELEASE)['partition']
    old=obj(source)
    past,enc=old_domains()
    for n in (9,10,11):
        cfg=read(T.with_name(f'outer-replay-{n}')/'results/config.json')
        assert sig(past)==cfg['historical']['hash'] and sig(enc)==cfg['historical']['enc_hash']
        past+=cfg['canon']
    a,b,c=[read(open_pin(z)) for z in old['sources']]
    assert sig(past)==a['digest'] and sig(enc)==a['encoder_hash']
    prior=past+enc+a['canon']
    for layer in (b,c):
        assert layer['history']==sig(prior)
        prior+=layer['canon']
    forbidden=set(obj(open_pin(c['registry']))['actors'])
    for v in c['slots'].values():
        for region in v['regions'].values():
            for item in region:
                for fold in item['folds']:forbidden.update(x[1] for x in fold['pairs'])
    assert old['actor_hash']==sig(sorted(forbidden))
    past_seeds=set(old['act'])|{n for s,k in DOMAINS.values() for n in range(s,s+k)}
    prior.extend(canon(n) for n in sorted(past_seeds))
    assert old['prior']==sig(prior)
    extra=set(sum(old['roles'].values(),[]))|{z[1] for z in old['blocked']}
    prior.extend(canon(n) for n in sorted(extra))
    # Include prior rejected and unconsumed tails too.
    forbidden.update(range(1934000000,1934801000))
    key=('seed','canon','low32','master')
    seen={k:set(z[k] for z in prior) for k in key}
    reserved=[];new={};rejected=[]
    for role,count,origin in [('pilot',128,2014600000),('confirmation',2048,2014700000)]:
        bucket=new[role]=[]
        for n in sorted(range(origin,origin+count+128),key=lambda i:sig(['CT1-assign-v1',role,i])):
            row=canon(n)
            if n in forbidden or any(row[k] in seen[k] for k in key):
                rejected.append([role,n]);continue
            for k in key:seen[k].add(row[k])
            reserved.append(row);bucket.append(n)
            if len(bucket)==count:break
        assert len(bucket)==count
    assert not (set(new['pilot']+new['confirmation'])&extra)
    cfg=read(POLICY)
    for v in [cfg['engine'],cfg['jb'],cfg['b40'],*cfg['outside'].values()]:
        assert sha(ASSET/v['path'])==v['sha256']
    pins=read(legacy.D/'native-v1/artifact.json')
    refs=[pins['binary'],pins['proof'],read(legacy.D/'layered-v1/artifact.json')['binary'],read(X/'build/ready.json')['binary']]
    for v in refs:open_pin(v)
    print(put(REG,dict(**stamp(),source=pin(source),prior=sig(prior),excluded=len(prior),actor=sig(sorted(forbidden)),
               reserved=reserved,roles=new,rejected=rejected,keys=key,policy=pin(POLICY) if ASSET in POLICY.parents else sha(POLICY),
               engines=refs,world_rule='CT1-assign-v1 stable digest prefix, no redraw')),len(rejected),flush=True)
if __name__=='__main__':allocate()
