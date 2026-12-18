from natural import *
from rp_register import identity as canon,old_domains,DOMAINS
def allocate():
    check_now();check_parent()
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
    old_ct=obj(REG)
    assert old_ct['excluded']==len(prior) and old_ct['prior']==sig(prior)
    prior.extend(old_ct['reserved'])
    seen={k:set(z[k] for z in prior) for k in key}
    reserved=[];new={};rejected=[]
    for role,count,origin in [('pilot',8,2014800000),('confirmation',2048,2014900000)]:
        bucket=new[role]=[]
        for n in sorted(range(origin,origin+count+128),key=lambda i:sig(['CT1N-world-v1',role,i])):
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
    candidates=read(P/'choices.json')['selection']
    selected=min((n for n in candidates if n.endswith('W40-TD')),key=lambda n:(candidates[n]['score'],n))
    assert NAME==selected and candidates[NAME]['step']==30720
    ck=candidates[NAME]
    assert ck['ckpt']['sha256']=='b1db99ae3422c7e60a95fcc774d2f68e0a49ae88605b397d996d6fad4eacca7a'
    open_pin(ck['ckpt'])
    assert free()>111000000000
    assert len(new['confirmation'])==2048 and len(reserved)==2056
    plan=dict(locked=now().isoformat(),code=version(),parent=pin(REG),head=BASE_ID,source=pin(source),
              blocked=len(prior),reserved=reserved,roles=new,rejected=rejected,model=NAME,weight=ck,engines=refs,policy=sha(POLICY),
              select='lowest TRAIN-1 dev RMSE within W40-TD, no reselection',order='CT1N-order-v1',
              primary='fresh P0 vs W40-TD natural Boss2Clear per start. Bounds on unknown outcomes, paired complete sensitivity.',
              interval='20000 PCG64(26121807) paired bootstrap percentile, exact two-sided McNemar on complete pairs',
              pilot=8,n=2048,workers=8,redraw=False)
    print(put(PLAN,plan),len(prior),len(rejected),flush=True)
if __name__=='__main__':allocate()
